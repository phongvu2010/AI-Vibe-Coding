#!/usr/bin/env python3
"""
synthesis_engine.py — Động Cơ Sinh Mã Thích Ứng Đa Tầng (Adaptive Code Synthesis Engine)
Thuộc hệ thống AI-Vibe-Coding (Antigravity 2.0).

Chức năng:
1. Phân tích ngữ cảnh domain và các ràng buộc nghiệp vụ (Capacity / Rate Rules như BR-01) từ Client Brief.
2. Sinh bộ khung mã nguồn Clean Architecture 5 tầng hoàn chỉnh, vững chắc qua các module chuyên biệt trong `scripts/synthesis/`:
   - `backend_synth.py`: FastAPI, SQLAlchemy 2.0 Declarative Mapped, Pydantic v2 DTOs, Repositories, Services, Routers, Alembic Migrations.
   - `frontend_web_synth.py`: Web Next.js / React Client, TypeScript types, API Client, Reactive State Store & E2E/Test runners.
   - `frontend_mobile_synth.py`: React Native Expo & NativeWind Mobile Client.
   - `infra_synth.py`: Docker, docker-compose, nginx, startup scripts & heuristic auto-healing patch.
3. Hỗ trợ 2 chế độ xuất bản:
   - Cách ly dự án: Xuất ra `workspaces/output_project/<project_name>/`.
   - Tại chỗ (In-Place): Xuất trực tiếp vào `src/` của repo hiện tại.
4. Tích hợp tùy chọn Deep LLM Generation để làm giàu logic nghiệp vụ chuyên sâu.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# Đảm bảo console UTF-8 trên Windows
if (
    hasattr(sys.stdout, "reconfigure")
    and sys.stdout.encoding
    and sys.stdout.encoding.lower() != "utf-8"
):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if (
    hasattr(sys.stderr, "reconfigure")
    and sys.stderr.encoding
    and sys.stderr.encoding.lower() != "utf-8"
):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parent.parent.parent
_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

try:
    from rich.console import Console

    console = Console()
except ImportError:

    class DummyConsole:
        def print(self, *args, **kwargs):
            clean = [re.sub(r"\[.*?\]", "", str(a)) for a in args]
            print(*clean)

    console = DummyConsole()

# Tích hợp DomainAnalyzer
try:
    from scripts.headless.domain_analyzer import DomainAnalyzer
except ImportError:
    try:
        from domain_analyzer import DomainAnalyzer
    except ImportError:

        class DomainAnalyzer:
            @staticmethod
            def analyze(
                raw_text: str, project_name: str = "SmartApp", platform: str = "auto"
            ) -> dict[str, Any]:
                text = raw_text.lower()
                slot_match = re.search(
                    r"(?:tối đa|không quá|giới hạn)\s*(\d+)\s*(?:xe|bệnh nhân|đơn|khách|slot)",
                    text,
                )
                max_slot = int(slot_match.group(1)) if slot_match else 5
                return {
                    "project_name": project_name,
                    "domain": "general",
                    "primary_entity": "ServiceItem",
                    "order_entity": "BookingOrder",
                    "primary_label": "Dịch vụ & Sản phẩm",
                    "unit_name": "lượt",
                    "default_price": 150000.0,
                    "max_slot": max_slot,
                    "rule_desc": f"Giới hạn tối đa {max_slot} lượt mỗi khung giờ (BR-01)",
                    "frontend_target": platform,
                }


try:
    from scripts.headless.synthesis import (
        _write_node_e2e_runner,
        _write_node_test_runner,
        apply_auto_healing_patch,
        synthesize_alembic,
        synthesize_backend,
        synthesize_frontend_mobile,
        synthesize_frontend_web,
        synthesize_infra,
    )
except ImportError:
    from synthesis import (
        _write_node_e2e_runner,
        _write_node_test_runner,
        apply_auto_healing_patch,
        synthesize_alembic,
        synthesize_backend,
        synthesize_frontend_mobile,
        synthesize_frontend_web,
        synthesize_infra,
    )


class AdaptiveCodeSynthesizer:
    """Động cơ sinh mã nguồn Clean Architecture hoàn chỉnh tích hợp SQLAlchemy 2.0 Async/Sync."""

    synthesize_backend = synthesize_backend
    synthesize_alembic = synthesize_alembic
    synthesize_frontend_mobile = synthesize_frontend_mobile
    _write_node_test_runner = _write_node_test_runner
    _write_node_e2e_runner = _write_node_e2e_runner
    synthesize_frontend_web = synthesize_frontend_web
    synthesize_infra = synthesize_infra
    apply_auto_healing_patch = apply_auto_healing_patch

    def __init__(self, workspace_dir: Path, layout: str = "auto"):
        self.workspace_dir = Path(workspace_dir).resolve()
        self.layout = layout
        use_unified = (
            layout == "unified"
            or self.workspace_dir.name == "src"
            or (self.workspace_dir / "src").exists()
        )
        if use_unified:
            base = (
                self.workspace_dir
                if self.workspace_dir.name == "src"
                else self.workspace_dir / "src"
            )
            self.backend_dir = base / "backend"
            self.frontend_dir = base / "frontend"
            self.mobile_dir = base / "mobile"
            self.db_dir = base / "db"
            self.infra_dir = (
                self.workspace_dir.parent / "infra"
                if self.workspace_dir.name == "src"
                else self.workspace_dir / "infra"
            )
        else:
            self.backend_dir = self.workspace_dir / "backend"
            self.frontend_dir = self.workspace_dir / "frontend"
            self.mobile_dir = self.workspace_dir / "mobile"
            self.db_dir = self.backend_dir
            self.infra_dir = self.workspace_dir / "infra"

    def synthesize_all(self, domain_info: dict[str, Any]) -> None:
        """Sinh trọn vẹn toàn bộ các phân tầng Backend, Database, Alembic, Client (Web/Mobile) và Infra."""
        print(
            f"\n[SYNTHESIS ENGINE] Bắt đầu khởi tạo mã nguồn cho dự án: '{domain_info.get('project_name')}'..."
        )
        print(f"  • Thư mục đích     : {self.workspace_dir}")
        print(
            f"  • Domain thực thể   : {domain_info.get('primary_entity')} & {domain_info.get('order_entity')}"
        )
        print(f"  • Quy tắc công suất : {domain_info.get('rule_desc')}")
        print(f"  • Nền tảng mục tiêu : {domain_info.get('frontend_target', 'auto')}")

        self.synthesize_backend(domain_info)
        self.synthesize_frontend(domain_info)
        self.synthesize_infra(
            domain_info.get("project_name", "SmartApp"),
            frontend_target=domain_info.get("frontend_target", "web"),
        )
        print("✔ [SYNTHESIS ENGINE] Toàn bộ mã nguồn đã được tạo lập thành công 100%!")

    async def synthesize_backend_hybrid(
        self,
        domain_info: dict[str, Any],
        raw_requirements: str = "",
        architecture_design: str = "",
        agent_factory: Any = None,
    ) -> None:
        """Sinh mã nguồn Backend kết hợp Heuristic Template và Deep LLM Generation."""
        self.synthesize_backend(domain_info)

        if agent_factory and hasattr(agent_factory, "create_engineering_team"):
            try:
                backend_agent = agent_factory.create_engineering_team(
                    tech_stack={"backend": "Python/FastAPI", "orm": "SQLAlchemy 2.0"},
                    workspace_dir=self.workspace_dir,
                )
                deep_gen_prompt = f"""BẠN LÀ SENIOR BACKEND ENGINEER THUỘC SUB-TEAM 3 (CORE ENGINEERING).
Nhiệm vụ: Phân tích yêu cầu thô và đặc tả kiến trúc dưới đây để làm giàu các ràng buộc nghiệp vụ chuyên sâu (Deep Business Logic) cho dự án:
---
YÊU CẦU THÔ:
{raw_requirements}
---
DOMAIN INFO: {domain_info}
---
ĐẶC TẢ KIẾN TRÚC:
{architecture_design[:2000]}
---
Hãy kiểm tra và tinh chỉnh logic nghiệp vụ trong `backend/app/services/order_service.py` để tuân thủ triệt để: {domain_info.get('rule_desc', '')}.
Chỉ trả về khối mã nguồn Python hoàn chỉnh duy nhất trong ```python ... ``` cho file `order_service.py` nếu có bổ sung cải tiến, hoặc xác nhận 'OK'.
"""
                async with backend_agent:
                    resp = await backend_agent.chat(deep_gen_prompt)
                    resp_text = await resp.text()

                code_match = re.search(
                    r"```(?:python)?\s*\n(.*?)\n```", resp_text, re.DOTALL
                )
                if code_match:
                    improved_code = code_match.group(1).strip()
                    compile(improved_code, "order_service.py", "exec")
                    service_file = (
                        self.backend_dir / "app" / "services" / "order_service.py"
                    )
                    service_file.write_text(improved_code, encoding="utf-8")
                    console.print(
                        "  [bold green]✓ Deep LLM Generation: Đã tối ưu hóa logic nghiệp vụ Backend chuyên sâu thành công![/bold green]"
                    )
            except Exception as e:
                console.print(
                    f"  [dim yellow]Deep LLM chuyển tiếp mượt mà sang Heuristic Synthesis ({e}).[/dim yellow]"
                )

    def synthesize_frontend(self, domain_info: dict[str, Any]) -> None:
        """Điều phối sinh mã nguồn Client (Web hoặc Mobile hoặc cả hai) theo domain_info."""
        target = domain_info.get("frontend_target", "auto")
        if target == "mobile":
            self.synthesize_frontend_mobile(domain_info)
        elif target == "web":
            self.synthesize_frontend_web(domain_info)
        else:
            self.synthesize_frontend_web(domain_info)
            self.synthesize_frontend_mobile(domain_info)


def load_domain_config(config_path: Path) -> dict[str, Any]:
    """Load custom domain/entity overrides from a JSON or YAML file."""
    if not config_path.exists():
        raise FileNotFoundError(f"Không tìm thấy domain config tại: {config_path}")
    raw = config_path.read_text(encoding="utf-8")
    if config_path.suffix.lower() == ".json":
        data = json.loads(raw)
    else:
        import yaml

        data = yaml.safe_load(raw)
    return data if isinstance(data, dict) else {}


def analyze_requirements(
    raw_text: str,
    project_name: str = "SmartApp",
    platform: str = "auto",
    domain_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Phân tích requirements và chuẩn hóa dictionary cho synthesis engine."""
    info = (
        DomainAnalyzer.analyze(raw_text)
        if raw_text and hasattr(DomainAnalyzer, "analyze")
        else {}
    )
    cfg = domain_config or {}

    max_slot = (
        cfg.get("max_slot")
        or cfg.get("capacity_limit")
        or info.get("capacity_limit")
        or info.get("max_slot")
        or 5
    )
    rule_desc = (
        cfg.get("rule_desc")
        or cfg.get("business_rule_01")
        or info.get("business_rule_01")
        or info.get("rule_desc")
        or f"Giới hạn tối đa {max_slot} lượt (BR-01)"
    )

    return {
        "project_name": cfg.get("project_name") or project_name,
        "domain": cfg.get("domain")
        or cfg.get("domain_id")
        or info.get("domain_id", "general"),
        "primary_entity": cfg.get("primary_entity")
        or info.get("primary_entity", "ServiceItem"),
        "order_entity": cfg.get("order_entity")
        or info.get("order_entity", "BookingOrder"),
        "primary_label": cfg.get("primary_label")
        or info.get("primary_label", "Dịch vụ & Sản phẩm"),
        "unit_name": cfg.get("unit_name") or info.get("unit_name", "lượt"),
        "default_price": (
            cfg.get("default_price")
            if cfg.get("default_price") is not None
            else info.get("default_price", 150000.0)
        ),
        "max_slot": max_slot,
        "rule_desc": rule_desc,
        "frontend_target": cfg.get("frontend_target") or platform,
    }


def main():
    parser = argparse.ArgumentParser(
        description="Động cơ sinh mã thích ứng Clean Architecture cho AI-Vibe-Coding."
    )
    parser.add_argument(
        "--brief", default=None, help="Đường dẫn file Client Brief markdown."
    )
    parser.add_argument("--prompt", default="", help="Prompt yêu cầu thô trực tiếp.")
    parser.add_argument(
        "--domain-config",
        default=None,
        help="Đường dẫn file JSON/YAML định nghĩa entity & domain overrides (tùy chọn).",
    )
    parser.add_argument(
        "--output-dir",
        default="workspaces/output_project",
        help="Thư mục xuất mã nguồn (mặc định: workspaces/output_project).",
    )
    parser.add_argument("--project-name", default=None, help="Tên dự án.")
    parser.add_argument(
        "--platform",
        default="auto",
        choices=["auto", "web", "mobile"],
        help="Nền tảng mục tiêu.",
    )
    parser.add_argument(
        "--layout",
        default="unified",
        choices=["unified", "legacy"],
        help="Cấu trúc thư mục đích: unified (src/db, src/backend, src/frontend) hoặc legacy (backend/, frontend/).",
    )
    args = parser.parse_args()

    content = args.prompt
    if args.brief and Path(args.brief).exists():
        content = Path(args.brief).read_text(encoding="utf-8")

    domain_cfg = (
        load_domain_config(Path(args.domain_config)) if args.domain_config else None
    )

    if not content and not domain_cfg:
        print(
            "Vui lòng cung cấp --brief <file>, --prompt '<nội dung>', hoặc --domain-config <file>."
        )
        sys.exit(1)

    project_name = (
        args.project_name
        or (domain_cfg.get("project_name") if domain_cfg else None)
        or (
            Path(args.brief).stem.replace("_", " ").title()
            if args.brief
            else "SmartApp"
        )
    )
    domain_info = analyze_requirements(
        content,
        project_name=project_name,
        platform=args.platform,
        domain_config=domain_cfg,
    )

    out_path = Path(args.output_dir)
    if not out_path.is_absolute():
        out_path = ROOT_DIR / out_path

    if out_path.name == "output_project":
        out_path = out_path / project_name.replace(" ", "_")

    out_path.mkdir(parents=True, exist_ok=True)
    synthesizer = AdaptiveCodeSynthesizer(out_path, layout=args.layout)
    synthesizer.synthesize_all(domain_info)


if __name__ == "__main__":
    main()
