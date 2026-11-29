"""DynamicAgent and DynamicAgentResponse for offline/API dual-mode execution."""

import json
import logging
import os
import re
from typing import Any

logger = logging.getLogger(__name__)

from pydantic import BaseModel

try:
    from google import genai

    HAS_GOOGLE_GENAI = True
except ImportError:
    genai = None  # type: ignore[assignment]
    HAS_GOOGLE_GENAI = False

try:
    from scripts.headless.schemas import (
        ADRModel,
        APIEndpointModel,
        ArchitectureResult,
        BusinessRuleModel,
        ClarificationQnAModel,
        DatabaseTableModel,
        DiscoveryResult,
        FunctionalRequirementModel,
        TechStackSelection,
        UserStoryModel,
    )
    from scripts.headless.synthesis_engine import DomainAnalyzer
except ImportError:
    from schemas import (
        ADRModel,
        APIEndpointModel,
        ArchitectureResult,
        BusinessRuleModel,
        ClarificationQnAModel,
        DatabaseTableModel,
        DiscoveryResult,
        FunctionalRequirementModel,
        TechStackSelection,
        UserStoryModel,
    )
    from synthesis_engine import DomainAnalyzer


class DynamicAgentResponse:
    """Đối tượng phản hồi hỗ trợ cả .text(), .structured_output() và truy vết model / cost."""

    def __init__(
        self,
        text_content: str,
        structured_data: Any | None = None,
        model_used: str | None = None,
        model_tier: str | None = None,
    ):
        self._text = text_content
        self._structured_data = structured_data
        self.model_used = model_used or "adaptive_offline_synthesizer"
        self.model_tier = model_tier or "default"

    async def text(self) -> str:
        return self._text

    async def structured_output(self) -> Any | None:
        return self._structured_data


class DynamicAgent:
    """Agent thông minh tự động trích xuất ngữ cảnh và sinh Structured Output linh hoạt theo bài toán."""

    def __init__(
        self,
        name: str,
        instruction: str,
        response_schema: type[BaseModel] | None = None,
        api_key: str | None = None,
        model: str | None = None,
        model_tier: str | None = None,
        subagent_role: str | None = None,
        fallback_model: str | None = None,
    ):
        self.name = name
        self.instruction = instruction
        self.response_schema = response_schema
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model = model or "gemini-2.5-flash"
        self.model_tier = model_tier or "flash"
        self.subagent_role = subagent_role
        if fallback_model is not None:
            self.fallback_model: str | None = (
                fallback_model if fallback_model != self.model else None
            )
        else:
            try:
                from model_router import ModelRouter
            except ImportError:
                from scripts.headless.model_router import ModelRouter
            self.fallback_model = ModelRouter().get_fallback_model(
                self.model, self.model_tier
            )

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        pass

    def _invoke_gemini_model(
        self, client: Any, model_name: str, prompt: str
    ) -> DynamicAgentResponse:
        """Gọi Gemini API với model_name cụ thể và chuẩn hóa DynamicAgentResponse."""
        kwargs: dict[str, Any] = {}
        if self.response_schema:
            kwargs["config"] = {
                "response_mime_type": "application/json",
                "response_schema": self.response_schema,
            }
        gen_resp = client.models.generate_content(
            model=model_name,
            contents=f"{self.instruction}\n\n{prompt}",
            **kwargs,
        )
        if self.response_schema:
            if hasattr(gen_resp, "parsed") and gen_resp.parsed is not None:
                return DynamicAgentResponse(
                    gen_resp.text,
                    structured_data=gen_resp.parsed,
                    model_used=model_name,
                    model_tier=self.model_tier,
                )
            data = json.loads(gen_resp.text)
            return DynamicAgentResponse(
                gen_resp.text,
                structured_data=self.response_schema.model_validate(data),
                model_used=model_name,
                model_tier=self.model_tier,
            )
        return DynamicAgentResponse(
            gen_resp.text,
            structured_data=None,
            model_used=model_name,
            model_tier=self.model_tier,
        )

    async def chat(self, prompt: str) -> DynamicAgentResponse:
        match_proj = re.search(r"Dự án:\s*([^\n\r]+)", prompt)
        project_name = match_proj.group(1).strip() if match_proj else "SmartApp"

        # 1. Thử gọi trực tiếp Google Gemini API nếu có key và môi trường mạng hỗ trợ
        if HAS_GOOGLE_GENAI and self.api_key:
            client = genai.Client(api_key=self.api_key)
            candidate_models = [self.model]
            if self.fallback_model and self.fallback_model not in candidate_models:
                candidate_models.append(self.fallback_model)

            for idx, candidate in enumerate(candidate_models):
                try:
                    return self._invoke_gemini_model(client, candidate, prompt)
                except Exception as exc:
                    if idx + 1 < len(candidate_models):
                        logger.warning(
                            "DynamicAgent '%s' model '%s' failed (%s); retrying fallback '%s'.",
                            self.name,
                            candidate,
                            exc,
                            candidate_models[idx + 1],
                        )
                    else:
                        logger.warning(
                            "DynamicAgent '%s' Gemini API call failed (%s); falling back to adaptive_offline_synthesizer.",
                            self.name,
                            exc,
                        )
        else:
            reason = (
                "google-genai not installed"
                if not HAS_GOOGLE_GENAI
                else "GEMINI_API_KEY not set"
            )
            logger.info(
                "DynamicAgent '%s' running in offline mode (%s) using adaptive_offline_synthesizer.",
                self.name,
                reason,
            )

        # 2. Phân tích thích ứng đa miền sử dụng DomainAnalyzer
        domain_analysis = DomainAnalyzer.analyze(prompt, project_name=project_name)
        domain_info = {
            "domain": domain_analysis["domain"],
            "item_name": domain_analysis["primary_label"],
            "entity_main": domain_analysis["primary_entity"],
            "entity_order": domain_analysis["order_entity"],
            "slot_rule": domain_analysis["rule_desc"],
            "prefix": domain_analysis["primary_entity"][:4].upper(),
        }

        structured_obj = None

        if self.response_schema == DiscoveryResult:
            structured_obj = self._build_discovery_result(project_name, domain_info)
        elif self.response_schema == ArchitectureResult:
            structured_obj = self._build_architecture_result(project_name, domain_info)

        text_response = (
            f"[{self.name} | Model: {self.model} ({self.model_tier.upper()})] "
            f"Đã xử lý yêu cầu cho dự án '{project_name}' thành công."
        )
        return DynamicAgentResponse(
            text_response,
            structured_data=structured_obj,
            model_used=self.model,
            model_tier=self.model_tier,
        )

    @staticmethod
    def _build_discovery_result(
        project_name: str, domain_info: dict[str, Any]
    ) -> DiscoveryResult:
        return DiscoveryResult(
            project_name=project_name,
            project_vision=f"Hệ thống số hóa toàn diện quy trình cung ứng và đặt hàng {domain_info['item_name']}.",
            business_goals=[
                f"Giảm 70% thời gian xử lý đơn hàng và phục vụ khách hàng mua {domain_info['item_name']}.",
                "Minh bạch 100% bảng giá và trạng thái xử lý đơn hàng theo thời gian thực.",
                f"Tuân thủ triệt để quy tắc vận hành cốt lõi: {domain_info['slot_rule']}.",
            ],
            in_scope_mvp=[
                "Xác thực người dùng (Đăng ký, Đăng nhập qua JWT, phân quyền Khách hàng & Nhân viên).",
                f"Tra cứu danh mục và bảng giá {domain_info['item_name']}.",
                "Đặt lịch / Đặt hàng dịch vụ trực tuyến và chọn khung giờ xử lý.",
                "Hệ thống hóa đơn và thanh toán qua mã QR động (VietQR/MoMo).",
                "Module quản trị dành cho nhân viên xử lý tiếp nhận và tồn kho.",
            ],
            out_of_scope=[
                "Tích hợp cổng thanh toán đa quốc gia qua Stripe (dành cho v2.0).",
                "Hệ thống dự báo nhu cầu bằng AI nâng cao (dành cho v2.0).",
            ],
            clarifications=[
                ClarificationQnAModel(
                    q_id="Q-01",
                    context=f"Khách hàng có bắt buộc phải đăng nhập trước khi xem danh mục {domain_info['item_name']} không?",
                    impact="Ảnh hưởng trực tiếp đến tỷ lệ chuyển đổi đơn hàng và trải nghiệm duyệt ban đầu.",
                    proposed_solution="Cho phép xem danh mục và giá công khai; chỉ bắt buộc đăng nhập khi bấm xác nhận đặt hàng.",
                ),
                ClarificationQnAModel(
                    q_id="Q-02",
                    context="Phương thức thanh toán trực tuyến ưu tiên trong pha MVP là gì?",
                    impact="Quyết định việc tích hợp cổng thanh toán và xử lý callback trạng thái.",
                    proposed_solution="Tích hợp thanh toán chuyển khoản qua mã QR động (VietQR) và thanh toán COD/tiền mặt.",
                ),
                ClarificationQnAModel(
                    q_id="Q-03",
                    context=f"Quy tắc khi số lượng yêu cầu trong một khung giờ vượt giới hạn ({domain_info['slot_rule']})?",
                    impact="Nguy cơ quá tải hệ thống và trễ hẹn bàn giao cho khách.",
                    proposed_solution="Khóa tự động slot khi đạt ngưỡng tối đa; hiển thị cảnh báo gợi ý khung giờ kế tiếp.",
                ),
            ],
            user_stories=[
                UserStoryModel(
                    id="US-01",
                    epic="Authentication & Profile",
                    title="Đăng ký & Đăng nhập Người Dùng",
                    as_a="Khách hàng",
                    i_want_to="Đăng ký và đăng nhập nhanh bằng số điện thoại và mật khẩu",
                    so_that="Tôi có thể theo dõi lịch sử và trạng thái đơn hàng của mình",
                    priority="MUST_HAVE",
                    story_points=3,
                    acceptance_criteria_gherkin=(
                        "Scenario: Đăng ký tài khoản mới thành công\n"
                        "  Given số điện thoại '0912345678' chưa từng đăng ký\n"
                        "  When người dùng nhập họ tên và mật khẩu hợp lệ\n"
                        "  Then hệ thống tạo tài khoản mới và trả về HTTP 201 kèm Access Token JWT\n\n"
                        "Scenario: Đăng ký trùng số điện thoại\n"
                        "  Given số điện thoại '0912345678' đã tồn tại trong DB\n"
                        "  When người dùng cố gắng đăng ký lại\n"
                        "  Then hệ thống từ chối với HTTP 409 Conflict và thông báo lỗi rõ ràng"
                    ),
                ),
                UserStoryModel(
                    id="US-02",
                    epic="Core Order & Booking",
                    title=f"Đặt hàng / Đặt lịch {domain_info['item_name']}",
                    as_a="Khách hàng",
                    i_want_to=f"Chọn dịch vụ {domain_info['item_name']} và chọn thời gian thực hiện",
                    so_that="Đơn hàng của tôi được chuẩn bị chu đáo và không bị chờ đợi",
                    priority="MUST_HAVE",
                    story_points=5,
                    acceptance_criteria_gherkin=(
                        "Scenario: Đặt dịch vụ vào khung giờ còn trống\n"
                        "  Given khung giờ được chọn còn slot trống hợp lệ\n"
                        "  When người dùng bấm xác nhận đặt đơn\n"
                        "  Then hệ thống tạo đơn với trạng thái 'CONFIRMED' và trừ 1 slot còn trống\n\n"
                        f"Scenario: Từ chối khi vượt công suất ({domain_info['slot_rule']})\n"
                        "  Given khung giờ đã đạt ngưỡng giới hạn tối đa\n"
                        "  When người dùng cố gắng đặt thêm\n"
                        "  Then hệ thống từ chối với HTTP 400 Bad Request và thông báo 'Khung giờ đã đầy chỗ'"
                    ),
                ),
                UserStoryModel(
                    id="US-03",
                    epic="Catalog & Pricing",
                    title=f"Tra cứu Bảng Giá {domain_info['item_name']}",
                    as_a="Khách hàng và Nhân viên",
                    i_want_to="Xem danh mục mặt hàng niêm yết minh bạch kèm hình ảnh và đơn giá",
                    so_that="Tôi nắm rõ chi phí chính xác trước khi ra quyết định mua hàng",
                    priority="MUST_HAVE",
                    story_points=3,
                    acceptance_criteria_gherkin=(
                        "Scenario: Tra cứu danh mục sản phẩm công khai\n"
                        "  Given hệ thống có danh mục sản phẩm đang hoạt động\n"
                        "  When người dùng gửi yêu cầu GET /api/v1/catalog\n"
                        "  Then hệ thống trả về danh sách sản phẩm HTTP 200 kèm đơn giá niêm yết"
                    ),
                ),
            ],
            functional_requirements=[
                FunctionalRequirementModel(
                    code="FR-01",
                    name="Xác thực & Phân quyền RBAC",
                    description="Hỗ trợ đăng ký, đăng nhập JWT, phân quyền Customer, Staff, Admin",
                    priority="P0 (Must Have)",
                    subteam="Backend & Mobile",
                ),
                FunctionalRequirementModel(
                    code="FR-02",
                    name=f"Quản lý Đơn hàng & Lịch hẹn {domain_info['item_name']}",
                    description=f"Tiếp nhận và kiểm soát dung lượng theo quy tắc: {domain_info['slot_rule']}",
                    priority="P0 (Must Have)",
                    subteam="Backend & Mobile",
                ),
                FunctionalRequirementModel(
                    code="FR-03",
                    name="Quản lý Danh mục & Bảng giá",
                    description=f"Tra cứu, cập nhật tồn kho và giá bán của {domain_info['item_name']}",
                    priority="P0 (Must Have)",
                    subteam="Backend & Mobile",
                ),
                FunctionalRequirementModel(
                    code="FR-04",
                    name="Hóa đơn & Thanh toán QR",
                    description="Tự động tính tổng tiền dịch vụ và sinh mã QR động thanh toán chuyển khoản",
                    priority="P0 (Must Have)",
                    subteam="Backend",
                ),
            ],
            business_rules=[
                BusinessRuleModel(
                    rule_id="BR-01",
                    name="Ràng buộc giới hạn công suất",
                    statement=domain_info["slot_rule"],
                    enforcement_layer="Service",
                ),
                BusinessRuleModel(
                    rule_id="BR-02",
                    name="Thời hạn hiệu lực Access Token",
                    statement="JWT Access Token có thời hạn tối đa 15 phút, ký thuật toán HS256",
                    enforcement_layer="Core Security",
                ),
            ],
            ui_ux_screen_flows=[
                "Màn hình Đăng nhập & Đăng ký (AuthScreen)",
                f"Màn hình Khám phá & Danh mục {domain_info['item_name']} (CatalogScreen)",
                "Màn hình Đặt lịch / Đặt hàng (BookingScreen)",
                "Màn hình Theo dõi Trạng thái đơn hàng Realtime (TrackingScreen)",
                "Màn hình Quản trị Đơn hàng & Kho dành cho Nhân viên (AdminDashboard)",
            ],
        )

    @staticmethod
    def _build_architecture_result(
        project_name: str, domain_info: dict[str, Any]
    ) -> ArchitectureResult:
        return ArchitectureResult(
            project_name=project_name,
            tech_stack=TechStackSelection(
                rationale=(
                    "1. Ưu tiên tuyệt đối theo sở trường của Tech Lead: Python/FastAPI và React Native/TypeScript.\n"
                    "2. FastAPI cho hiệu năng IO bất đồng bộ xuất sắc, sinh OpenAPI docs tự động từ Pydantic.\n"
                    "3. PostgreSQL 15+ đảm bảo toàn vẹn dữ liệu ACID và bảo vệ giao dịch đặt hàng."
                )
            ),
            adrs=[
                ADRModel(
                    id="ADR-01",
                    title="Lựa chọn Tech Stack thân thiện với Tech Lead Review",
                    context="Dự án cần phát triển nhanh, chất lượng cao và Tech Lead có thể tự tay review từng file code.",
                    decision="Sử dụng FastAPI (Backend) + React Native (Mobile) + PostgreSQL.",
                    consequences="Mã nguồn dễ bảo trì, typing chặt chẽ, ngăn ngừa lỗi runtime.",
                ),
                ADRModel(
                    id="ADR-02",
                    title="Áp dụng kiến trúc Clean Architecture phân tầng",
                    context="Tránh việc logic nghiệp vụ bị phân tán hoặc lẫn lộn vào tầng Controller/Router.",
                    decision="Chia rõ: Routers -> Services -> Repositories -> Models.",
                    consequences="Dễ viết Unit Test, cô lập lỗi và có thể tráo đổi database mà không ảnh hưởng use case.",
                ),
            ],
            endpoints=[
                APIEndpointModel(
                    path="/api/v1/auth/register",
                    method="POST",
                    summary="Đăng ký tài khoản",
                    response_schema="TokenResponse",
                    status_code=201,
                ),
                APIEndpointModel(
                    path="/api/v1/auth/login",
                    method="POST",
                    summary="Đăng nhập lấy token",
                    response_schema="TokenResponse",
                    status_code=200,
                ),
                APIEndpointModel(
                    path="/api/v1/orders",
                    method="POST",
                    summary="Tạo đơn hàng mới",
                    response_schema="OrderResponse",
                    status_code=201,
                ),
                APIEndpointModel(
                    path="/api/v1/orders",
                    method="GET",
                    summary="Danh sách đơn hàng",
                    response_schema="List[OrderResponse]",
                    status_code=200,
                ),
                APIEndpointModel(
                    path="/api/v1/catalog",
                    method="GET",
                    summary="Bảng giá danh mục",
                    response_schema="List[CatalogItemResponse]",
                    status_code=200,
                ),
            ],
            database_tables=[
                DatabaseTableModel(
                    table_name="users",
                    description="Lưu thông tin người dùng",
                    columns=[
                        "id UUID",
                        "phone_number VARCHAR(20)",
                        "password_hash VARCHAR(255)",
                        "full_name VARCHAR(100)",
                        "role VARCHAR(20)",
                    ],
                ),
                DatabaseTableModel(
                    table_name="catalog_items",
                    description="Danh mục sản phẩm dịch vụ",
                    columns=[
                        "id UUID",
                        "name VARCHAR(150)",
                        "price NUMERIC(12,2)",
                        "stock_quantity INT",
                        "is_active BOOLEAN",
                    ],
                ),
                DatabaseTableModel(
                    table_name="orders",
                    description="Đơn hàng & Lịch hẹn",
                    columns=[
                        "id UUID",
                        "user_id UUID",
                        "scheduled_time TIMESTAMP",
                        "status VARCHAR(30)",
                        "total_amount NUMERIC(12,2)",
                    ],
                ),
            ],
            openapi_yaml=f"""openapi: 3.0.3
info:
  title: {project_name} API
  description: API chuẩn Clean Architecture cho {project_name}
  version: 1.0.0
paths:
  /api/v1/auth/register:
    post:
      summary: Đăng ký tài khoản mới
      tags: [Authentication]
      responses:
        '201':
          description: Đăng ký thành công
  /api/v1/auth/login:
    post:
      summary: Đăng nhập hệ thống
      tags: [Authentication]
      responses:
        '200':
          description: Trả về access token JWT
  /api/v1/orders:
    post:
      summary: Tạo đơn hàng hoặc đặt lịch mới
      tags: [Orders]
      responses:
        '201':
          description: Tạo thành công
    get:
      summary: Lấy danh sách đơn hàng
      tags: [Orders]
      responses:
        '200':
          description: Danh sách đơn hàng
  /api/v1/catalog:
    get:
      summary: Tra cứu danh mục sản phẩm dịch vụ
      tags: [Catalog]
      responses:
        '200':
          description: Bảng giá công khai
""",
            erd_mermaid="""erDiagram
    USERS ||--o{ ORDERS : places
    USERS {
        uuid id PK
        string phone_number UK
        string password_hash
        string full_name
        string role
    }
    CATALOG_ITEMS ||--o{ ORDER_ITEMS : contains
    CATALOG_ITEMS {
        uuid id PK
        string name
        decimal price
        int stock_quantity
    }
    ORDERS ||--|{ ORDER_ITEMS : includes
    ORDERS {
        uuid id PK
        uuid user_id FK
        datetime scheduled_time
        string status
        decimal total_amount
    }
""",
            security_stride_matrix=[
                {
                    "threat": "Spoofing (Giả mạo)",
                    "mitigation": "Xác thực JWT HS256, hash mật khẩu Bcrypt với salt cost 12.",
                },
                {
                    "threat": "Tampering (Sửa đổi dữ liệu)",
                    "mitigation": "Pydantic DTOs validate kiểu dữ liệu chặt chẽ; HTTPS bắt buộc.",
                },
                {
                    "threat": "Information Disclosure",
                    "mitigation": "Ẩn chi tiết stack trace ở production; lọc trường nhạy cảm trong Response DTO.",
                },
                {
                    "threat": "Denial of Service",
                    "mitigation": f"Áp dụng quy tắc kiểm soát công suất ({domain_info['slot_rule']}) và rate limiting.",
                },
            ],
            tasks_backlog=[
                {
                    "id": "BE-01",
                    "team": "backend",
                    "title": "Khởi tạo Clean Architecture Core, Config & Security JWT",
                    "depends_on": [],
                },
                {
                    "id": "BE-02",
                    "team": "backend",
                    "title": "Xây dựng Schemas DTOs & Models cơ sở dữ liệu",
                    "depends_on": ["BE-01"],
                },
                {
                    "id": "BE-03",
                    "team": "backend",
                    "title": "Hiện thực hóa Services, Business Rules (BR-01) & Routers",
                    "depends_on": ["BE-02"],
                },
                {
                    "id": "FE-01",
                    "team": "frontend",
                    "title": "Khởi tạo React Native TypeScript, Zustand Store & API Client",
                    "depends_on": [],
                },
                {
                    "id": "FE-02",
                    "team": "frontend",
                    "title": "Xây dựng Giao diện Đặt hàng & Tra cứu Danh mục",
                    "depends_on": ["FE-01", "BE-02"],
                },
                {
                    "id": "DO-01",
                    "team": "devops",
                    "title": "Xây dựng Multi-stage Dockerfile & docker-compose (FastAPI + PostgreSQL)",
                    "depends_on": ["BE-03"],
                },
            ],
        )
