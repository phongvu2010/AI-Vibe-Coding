import os
import re
from pathlib import Path
from typing import Any

from pydantic import BaseModel

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent.parent.parent / ".env")
except ImportError:
    load_dotenv = None

try:
    from google.antigravity import Agent, CapabilitiesConfig, LocalAgentConfig
    from google.antigravity.hooks import policy
    from google.antigravity.types import BuiltinTools

    HAS_ANTIGRAVITY_SDK = True
except ImportError:
    try:
        from google.antigravity import Agent, LocalAgentConfig, types

        HAS_ANTIGRAVITY_SDK = True
        CapabilitiesConfig = getattr(types, "CapabilitiesConfig", None)
        policy = None
        BuiltinTools = getattr(types, "BuiltinTools", None)
    except ImportError:
        HAS_ANTIGRAVITY_SDK = False
        Agent = None
        LocalAgentConfig = None
        CapabilitiesConfig = None
        policy = None
        BuiltinTools = None

try:
    from scripts.headless.schemas import (
        ArchitectureResult,
        DiscoveryResult,
        QAReportResult,
    )
except ImportError:
    from schemas import (
        ArchitectureResult,
        DiscoveryResult,
        QAReportResult,
    )

try:
    from scripts.headless.model_router import ModelRouter
except ImportError:
    from model_router import ModelRouter

try:
    from scripts.headless.core.dynamic_agent import (  # noqa: F401
        DynamicAgent,
        DynamicAgentResponse,
    )
except ImportError:
    from core.dynamic_agent import DynamicAgent, DynamicAgentResponse  # noqa: F401


class AgentFactory:
    """Factory khởi tạo các Agents và Sub-Teams sử dụng Google Antigravity SDK & Native Tooling."""

    def __init__(self, base_dir: Path, api_key: str | None = None):
        self.base_dir = base_dir
        if load_dotenv and (base_dir / ".env").exists():
            load_dotenv(base_dir / ".env")
        self.config_dir = base_dir / "config"
        self.skills_dir = (
            (base_dir / ".agent" / "skills")
            if (base_dir / ".agent" / "skills").exists()
            else (base_dir / "skills")
        )
        self.prompts_dir = base_dir / "config" / "prompts"
        self.rules_dir = (
            (base_dir / ".agent" / "rules")
            if (base_dir / ".agent" / "rules").exists()
            else (base_dir / "rules")
        )
        self.agents_dir = base_dir / ".agent" / "agents"
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.model_router = ModelRouter(self.config_dir / "model_router.yaml")

    _SUBTEAM_TO_AGENT_SSOT = {
        "subteam_1_discovery.md": "discovery-squad.md",
        "subteam_2_architecture.md": "architecture-squad.md",
        "subteam_3_engineering.md": "dev-squad.md",
        "subteam_4_qa.md": "qa-squad.md",
        "subteam_5_release.md": "release-squad.md",
        "subteam_6_fast_track.md": "fast-track-squad.md",
    }

    def _read_prompt(self, filename: str) -> str:
        """Đọc system instructions từ .agent/agents/ làm Single Source of Truth (SSOT)."""
        canonical_filename = self._SUBTEAM_TO_AGENT_SSOT.get(filename, filename)

        # 1. Đọc từ .agent/agents/ (SSOT chuẩn Antigravity 2.0)
        if hasattr(self, "agents_dir") and self.agents_dir.exists():
            for candidate in (canonical_filename, filename):
                agent_path = self.agents_dir / candidate
                if agent_path.exists():
                    text = agent_path.read_text(encoding="utf-8")
                    clean_body = re.sub(
                        r"^---\s*\n.*?\n---\s*\n", "", text, flags=re.DOTALL
                    )
                    return clean_body.strip()

        # 2. Fallback dự phòng (nếu có config/prompts)
        if hasattr(self, "prompts_dir") and self.prompts_dir.exists():
            prompt_path = self.prompts_dir / filename
            if prompt_path.exists():
                return prompt_path.read_text(encoding="utf-8").strip()
        return ""

    def _load_rules(self) -> str:
        """Đọc toàn bộ quy tắc phát triển để đưa vào system instructions."""
        rules_text = []
        if self.rules_dir.exists():
            for rf in sorted(self.rules_dir.glob("*.md")):
                rules_text.append(
                    f"### RULE: {rf.name}\n{rf.read_text(encoding='utf-8')}\n"
                )
        return "\n".join(rules_text)

    def get_available_mcp_servers(self) -> list[dict[str, Any]]:
        """Phát hiện các MCP Servers khả dụng trong Antigravity 2.0 (~/.gemini/antigravity/mcp)."""
        mcp_dirs = [
            Path(os.path.expanduser("~/.gemini/antigravity/mcp")),
            self.base_dir / ".gemini" / "antigravity" / "mcp",
        ]
        available_mcps = []
        for mcp_root in mcp_dirs:
            if mcp_root.exists() and mcp_root.is_dir():
                for d in mcp_root.iterdir():
                    if d.is_dir() and not d.name.startswith("."):
                        tools = [t.stem for t in d.glob("*.json")]
                        available_mcps.append(
                            {"name": d.name, "path": str(d), "tools": tools}
                        )
        return available_mcps

    def _get_mcp_context_instructions(self) -> str:
        """Sinh chỉ dẫn khai thác MCP Servers cho Agents trên Antigravity 2.0."""
        mcps = self.get_available_mcp_servers()
        if not mcps:
            return ""
        lines = [
            "\n### TẬN DỤNG CÁC MCP SERVERS KHẢ DỤNG TRÊN ANTIGRAVITY 2.0:",
            "Các Agents được trang bị quyền truy vấn các MCP tools sau để hỗ trợ thẩm định và phát triển:",
        ]
        for m in mcps:
            tools_str = ", ".join(m["tools"][:6]) if m["tools"] else "native tools"
            lines.append(f"- MCP Server `{m['name']}`: Công cụ khả dụng: [{tools_str}]")
        lines.append(
            "- Sub-Team 2 & 3: Ưu tiên dùng `gemini-api_gemini-api-docs` (`gemini_search_docs`, `gemini_get_doc`) để tra cứu chuẩn SDK Google GenAI & OpenAPI specs mới nhất."
        )
        lines.append(
            "- Sub-Team 1 & 4: Ưu tiên dùng `gemini-notebook-mcp` (`notebook_query`, `notebook_list`, `research_start`) để tra cứu tài liệu nghiệp vụ tham khảo."
        )
        return "\n".join(lines) + "\n"

    def create_discovery_team(
        self,
        tech_lead_profile: dict[str, Any],
        response_schema: type[BaseModel] | None = DiscoveryResult,
        model: str | None = None,
        subagent_role: str | None = None,
    ):
        """Khởi tạo Sub-Team 1: Product Discovery hỗ trợ Structured Output & MCP Servers (Tier: FLASH)."""
        resolved_model, tier = (
            self.model_router.get_model_for_team(
                "discovery_team", subagent_role=subagent_role
            )
            if not model
            else (model, "custom")
        )
        prompt = self._read_prompt("subteam_1_discovery.md")
        rules = self._load_rules()
        mcp_context = self._get_mcp_context_instructions()
        role_note = f" (Vai trò chuyên biệt: {subagent_role})" if subagent_role else ""
        system_instruction = f"""
{prompt}

HỆ THỐNG TIÊU CHUẨN & QUY TẮC CỐT LÕI:
{rules}
{mcp_context}
HỒ SƠ TECH LEAD & HỆ THỐNG:
- Tech Lead ưu tiên review: {tech_lead_profile.get('tech_lead', {}).get('familiar_stacks', {})}
- Mô hình nhận thức phân bổ: {resolved_model} (Tier: {tier.upper()}){role_note}
- Mục tiêu: Chuyển đổi yêu cầu thô từ khách hàng thành đặc tả có cấu trúc chuẩn xác (PRD, Gherkin User Stories, UI/UX Flows).
"""
        if HAS_ANTIGRAVITY_SDK and self.api_key:
            cap = (
                CapabilitiesConfig(enable_subagents=True)
                if CapabilitiesConfig
                else None
            )
            config_kwargs = {
                "api_key": self.api_key,
                "skills_paths": (
                    [str(self.skills_dir)] if self.skills_dir.exists() else None
                ),
                "system_instructions": system_instruction,
                "model": resolved_model,
            }
            if cap:
                config_kwargs["capabilities"] = cap
            if response_schema:
                config_kwargs["response_schema"] = response_schema
            if policy and hasattr(policy, "allow_all"):
                config_kwargs["policies"] = [policy.allow_all()]
            return Agent(
                LocalAgentConfig(
                    **{k: v for k, v in config_kwargs.items() if v is not None}
                )
            )

        return DynamicAgent(
            "Discovery Sub-Team",
            system_instruction,
            response_schema=response_schema,
            api_key=self.api_key,
            model=resolved_model,
            model_tier=tier,
            subagent_role=subagent_role,
        )

    def create_architecture_team(
        self,
        tech_lead_profile: dict[str, Any],
        response_schema: type[BaseModel] | None = ArchitectureResult,
        model: str | None = None,
        subagent_role: str | None = None,
    ):
        """Khởi tạo Sub-Team 2: Architecture & Planning (Tier: PRO)."""
        resolved_model, tier = (
            self.model_router.get_model_for_team(
                "architecture_team", subagent_role=subagent_role
            )
            if not model
            else (model, "custom")
        )
        prompt = self._read_prompt("subteam_2_architecture.md")
        profile_notes = (
            tech_lead_profile.get("tech_lead", {})
            .get("architectural_preference", {})
            .get("explanation", "")
        )
        rules = self._load_rules()
        mcp_context = self._get_mcp_context_instructions()
        role_note = f" (Vai trò chuyên biệt: {subagent_role})" if subagent_role else ""
        system_instruction = f"""
{prompt}

TIÊU CHUẨN KIẾN TRÚC & CODING:
{rules}
{mcp_context}
MÔ HÌNH NHẬN THỨC PHÂN BỔ: {resolved_model} (Tier: {tier.upper()}){role_note}
ĐẶC BIỆT LƯU Ý VỀ TECH STACK THEO YÊU CẦU CỦA TECH LEAD:
{profile_notes}
Nếu yêu cầu bài toán phù hợp, HÃY ƯU TIÊN CHỌN:
- Backend: Python (FastAPI v0.110+) + SQLAlchemy 2.0 Async + Pydantic v2
- Frontend / Mobile: React Native (TypeScript) hoặc Next.js
- Database: PostgreSQL 15+ & Redis Cache
"""
        if HAS_ANTIGRAVITY_SDK and self.api_key:
            cap = (
                CapabilitiesConfig(enable_subagents=True)
                if CapabilitiesConfig
                else None
            )
            config_kwargs = {
                "api_key": self.api_key,
                "skills_paths": (
                    [str(self.skills_dir)] if self.skills_dir.exists() else None
                ),
                "system_instructions": system_instruction,
                "model": resolved_model,
            }
            if cap:
                config_kwargs["capabilities"] = cap
            if response_schema:
                config_kwargs["response_schema"] = response_schema
            if policy and hasattr(policy, "allow_all"):
                config_kwargs["policies"] = [policy.allow_all()]
            return Agent(
                LocalAgentConfig(
                    **{k: v for k, v in config_kwargs.items() if v is not None}
                )
            )

        return DynamicAgent(
            "Architecture Sub-Team",
            system_instruction,
            response_schema=response_schema,
            api_key=self.api_key,
            model=resolved_model,
            model_tier=tier,
            subagent_role=subagent_role,
        )

    def create_engineering_team(
        self,
        tech_stack: dict[str, Any],
        workspace_dir: Path | None = None,
        model: str | None = None,
        subagent_role: str | None = None,
    ):
        """Khởi tạo Sub-Team 3: Core Engineering (Tier: PRO/FLASH Hybrid)."""
        resolved_model, tier = (
            self.model_router.get_model_for_team(
                "engineering_team", subagent_role=subagent_role
            )
            if not model
            else (model, "custom")
        )
        prompt = self._read_prompt("subteam_3_engineering.md")
        rules = self._load_rules()
        mcp_context = self._get_mcp_context_instructions()
        role_note = f" (Vai trò chuyên biệt: {subagent_role})" if subagent_role else ""
        system_instruction = f"""
{prompt}

TIÊU CHUẨN MÃ NGUỒN:
{rules}
{mcp_context}
MÔ HÌNH NHẬN THỨC PHÂN BỔ: {resolved_model} (Tier: {tier.upper()}){role_note}
TECH STACK ĐÃ PHÊ DUYỆT BỞI TECH LEAD:
{tech_stack}
Hãy lập trình mã nguồn hoàn chỉnh chuẩn Clean Architecture, type hints đầy đủ, và tương thích 100% với openapi.yaml.
"""
        if HAS_ANTIGRAVITY_SDK and self.api_key:
            cap = (
                CapabilitiesConfig(enable_subagents=True)
                if CapabilitiesConfig
                else None
            )
            config_kwargs = {
                "api_key": self.api_key,
                "skills_paths": (
                    [str(self.skills_dir)] if self.skills_dir.exists() else None
                ),
                "system_instructions": system_instruction,
                "model": resolved_model,
            }
            if cap:
                config_kwargs["capabilities"] = cap
            if policy and hasattr(policy, "allow_all"):
                config_kwargs["policies"] = [policy.allow_all()]
            return Agent(
                LocalAgentConfig(
                    **{k: v for k, v in config_kwargs.items() if v is not None}
                )
            )

        return DynamicAgent(
            "Engineering Sub-Team",
            system_instruction,
            api_key=self.api_key,
            model=resolved_model,
            model_tier=tier,
            subagent_role=subagent_role,
        )

    def create_qa_team(
        self,
        response_schema: type[BaseModel] | None = QAReportResult,
        model: str | None = None,
        subagent_role: str | None = None,
    ):
        """Khởi tạo Sub-Team 4: QA & Security (Tier: FLASH với Dual-Tier PRO Audit)."""
        resolved_model, tier = (
            self.model_router.get_model_for_team("qa_team", subagent_role=subagent_role)
            if not model
            else (model, "custom")
        )
        prompt = self._read_prompt("subteam_4_qa.md")
        rules = self._load_rules()
        mcp_context = self._get_mcp_context_instructions()
        role_note = f" (Vai trò chuyên biệt: {subagent_role})" if subagent_role else ""
        system_instruction = f"""
{prompt}

TIÊU CHÍ REVIEW & BẢO MẬT:
{rules}
{mcp_context}
MÔ HÌNH NHẬN THỨC PHÂN BỔ: {resolved_model} (Tier: {tier.upper()}){role_note}
"""
        if HAS_ANTIGRAVITY_SDK and self.api_key:
            cap = (
                CapabilitiesConfig(enable_subagents=True)
                if CapabilitiesConfig
                else None
            )
            config_kwargs = {
                "api_key": self.api_key,
                "skills_paths": (
                    [str(self.skills_dir)] if self.skills_dir.exists() else None
                ),
                "system_instructions": system_instruction,
                "model": resolved_model,
            }
            if cap:
                config_kwargs["capabilities"] = cap
            if response_schema:
                config_kwargs["response_schema"] = response_schema
            if policy and hasattr(policy, "allow_all"):
                config_kwargs["policies"] = [policy.allow_all()]
            return Agent(
                LocalAgentConfig(
                    **{k: v for k, v in config_kwargs.items() if v is not None}
                )
            )

        return DynamicAgent(
            "QA & Security Sub-Team",
            system_instruction,
            response_schema=response_schema,
            api_key=self.api_key,
            model=resolved_model,
            model_tier=tier,
            subagent_role=subagent_role,
        )

    def create_release_team(
        self, model: str | None = None, subagent_role: str | None = None
    ):
        """Khởi tạo Sub-Team 5: Release & Handover (Tier: FLASH-LITE)."""
        resolved_model, tier = (
            self.model_router.get_model_for_team(
                "release_team", subagent_role=subagent_role
            )
            if not model
            else (model, "custom")
        )
        prompt = self._read_prompt("subteam_5_release.md")
        mcp_context = self._get_mcp_context_instructions()
        role_note = f" (Vai trò chuyên biệt: {subagent_role})" if subagent_role else ""
        system_instruction = f"{prompt}\n{self._load_rules()}\n{mcp_context}\nMÔ HÌNH NHẬN THỨC PHÂN BỔ: {resolved_model} (Tier: {tier.upper()}){role_note}"
        if HAS_ANTIGRAVITY_SDK and self.api_key:
            cap = (
                CapabilitiesConfig(enable_subagents=True)
                if CapabilitiesConfig
                else None
            )
            config_kwargs = {
                "api_key": self.api_key,
                "skills_paths": (
                    [str(self.skills_dir)] if self.skills_dir.exists() else None
                ),
                "system_instructions": system_instruction,
                "model": resolved_model,
            }
            if cap:
                config_kwargs["capabilities"] = cap
            if policy and hasattr(policy, "allow_all"):
                config_kwargs["policies"] = [policy.allow_all()]
            return Agent(
                LocalAgentConfig(
                    **{k: v for k, v in config_kwargs.items() if v is not None}
                )
            )

        return DynamicAgent(
            "Release & Handover Sub-Team",
            system_instruction,
            api_key=self.api_key,
            model=resolved_model,
            model_tier=tier,
            subagent_role=subagent_role,
        )

    def create_fast_track_team(
        self,
        workspace_dir: Path | None = None,
        model: str | None = None,
        subagent_role: str | None = None,
    ):
        """Khởi tạo Sub-Team Fast-Track (AI Team Dev) tích hợp Producer Remy, Dev Nova/Sage/Milo và QA Ivy (Tier: FLASH/PRO)."""
        resolved_model, tier = (
            self.model_router.get_model_for_team(
                "fast_track_team", subagent_role=subagent_role
            )
            if not model
            else (model, "custom")
        )
        prompt = self._read_prompt("subteam_6_fast_track.md")
        rules = self._load_rules()
        mcp_context = self._get_mcp_context_instructions()
        role_note = f" (Vai trò chuyên biệt: {subagent_role})" if subagent_role else ""
        system_instruction = f"""
{prompt}

HỆ THỐNG TIÊU CHUẨN & QUY TẮC CỐT LÕI:
{rules}
{mcp_context}
MÔ HÌNH NHẬN THỨC PHÂN BỔ: {resolved_model} (Tier: {tier.upper()}){role_note}
Nhiệm vụ: Phân tích task nhanh, lập kế hoạch tác vụ cục bộ, sinh mã nguồn tuân thủ Clean Architecture 5 tầng, quản lý migration và kiểm thử zero drift.
"""
        if HAS_ANTIGRAVITY_SDK and self.api_key:
            cap = (
                CapabilitiesConfig(enable_subagents=True)
                if CapabilitiesConfig
                else None
            )
            config_kwargs = {
                "api_key": self.api_key,
                "skills_paths": (
                    [str(self.skills_dir)] if self.skills_dir.exists() else None
                ),
                "system_instructions": system_instruction,
                "model": resolved_model,
            }
            if cap:
                config_kwargs["capabilities"] = cap
            if policy and hasattr(policy, "allow_all"):
                config_kwargs["policies"] = [policy.allow_all()]
            return Agent(
                LocalAgentConfig(
                    **{k: v for k, v in config_kwargs.items() if v is not None}
                )
            )

        return DynamicAgent(
            "Fast-Track Agile Dev Team",
            system_instruction,
            api_key=self.api_key,
            model=resolved_model,
            model_tier=tier,
            subagent_role=subagent_role,
        )

    def list_subteams(self) -> list:
        """Liệt kê danh sách các Native Sub-Teams từ .agent/agents/*-squad.md (SSOT)."""
        subteams = []
        seen_names: set[str] = set()
        candidate_files: list[Path] = []
        if hasattr(self, "agents_dir") and self.agents_dir.exists():
            candidate_files.extend(sorted(self.agents_dir.glob("*-squad.md")))

        for sf in candidate_files:
            text = sf.read_text(encoding="utf-8")
            match = re.search(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
            meta = {}
            if match:
                for line in match.group(1).splitlines():
                    if ":" in line:
                        k, v = line.split(":", 1)
                        meta[k.strip()] = v.strip().strip('"').strip("'")
            name = meta.get("name", sf.stem)
            if name in seen_names:
                continue
            seen_names.add(name)
            model_id, tier = self.model_router.get_model_for_team(sf.stem)
            tier_display = meta.get("model", tier).upper()
            if sf.stem in ("dev-squad", "subteam_3_engineering") or name in (
                "dev-squad",
                "engineering_team",
            ):
                tier_display = "PRO (HYBRID)"
            subteams.append(
                {
                    "id": sf.stem,
                    "name": name,
                    "role": meta.get("role", "SDLC Subagent"),
                    "tier": tier_display,
                    "model_id": model_id,
                    "description": meta.get("description", ""),
                    "path": str(sf),
                }
            )
        return subteams

    def get_subteam(self, team_name: str, **kwargs):
        """Khởi tạo Native Sub-Team tương ứng theo tên gọi (@discovery_team, @architecture_team, v.v.)."""
        clean_name = team_name.lower().replace("-", "_").replace("@", "")
        model_override = kwargs.get("model")
        subagent_role = kwargs.get("subagent_role")
        if "discovery" in clean_name or "subteam_1" in clean_name:
            tech_lead_profile = kwargs.get(
                "tech_lead_profile",
                {"tech_lead": {"familiar_stacks": {"backend": ["Python (FastAPI)"]}}},
            )
            return self.create_discovery_team(
                tech_lead_profile=tech_lead_profile,
                model=model_override,
                subagent_role=subagent_role,
            )
        elif "architecture" in clean_name or "subteam_2" in clean_name:
            tech_lead_profile = kwargs.get(
                "tech_lead_profile",
                {"tech_lead": {"familiar_stacks": {"backend": ["Python (FastAPI)"]}}},
            )
            return self.create_architecture_team(
                tech_lead_profile=tech_lead_profile,
                model=model_override,
                subagent_role=subagent_role,
            )
        elif "engineering" in clean_name or "subteam_3" in clean_name:
            tech_stack = kwargs.get(
                "tech_stack", {"backend": "Python/FastAPI", "frontend": "React Native"}
            )
            return self.create_engineering_team(
                tech_stack=tech_stack,
                workspace_dir=kwargs.get("workspace_dir"),
                model=model_override,
                subagent_role=subagent_role,
            )
        elif "qa" in clean_name or "subteam_4" in clean_name or "quality" in clean_name:
            return self.create_qa_team(
                model=model_override, subagent_role=subagent_role
            )
        elif (
            "release" in clean_name
            or "subteam_5" in clean_name
            or "handover" in clean_name
        ):
            return self.create_release_team(
                model=model_override, subagent_role=subagent_role
            )
        elif (
            "fast_track" in clean_name
            or "ai_team_dev" in clean_name
            or "tactical" in clean_name
            or "subteam_6" in clean_name
        ):
            return self.create_fast_track_team(
                workspace_dir=kwargs.get("workspace_dir"),
                model=model_override,
                subagent_role=subagent_role,
            )
        else:
            raise ValueError(
                f"Không nhận diện được Sub-Team: '{team_name}'. Các Sub-Teams hợp lệ: discovery_team, architecture_team, engineering_team, qa_team, release_team, fast_track_team (ai_team_dev)."
            )


def main(argv=None):
    import argparse
    import asyncio

    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table

    console = Console()
    parser = argparse.ArgumentParser(
        description="Google Antigravity 2.0 Native Subagent Dispatcher & Model Allocator"
    )
    parser.add_argument(
        "--list",
        action="store_true",
        help="Liệt kê toàn bộ Native Sub-Teams trong .agent/agents/*-squad.md kèm Model Tier",
    )
    parser.add_argument(
        "--models",
        action="store_true",
        help="Hiển thị Ma Trận Phân Bổ Mô Hình AI & Tối Ưu Chi Phí Token (Model Allocation Matrix)",
    )
    parser.add_argument(
        "--subteam",
        help="Tên Sub-Team cần triệu hồi (vd: discovery_team, architecture_team, engineering_team, qa_team, release_team)",
    )
    parser.add_argument(
        "--role",
        default=None,
        help="Vai trò subagent cụ thể (vd: backend_engineer, frontend_engineer, code_reviewer, dev_sage)",
    )
    parser.add_argument(
        "--prompt", help="Chỉ thị hoặc context yêu cầu gửi đến Sub-Team"
    )
    parser.add_argument("--project", default="SmartApp", help="Tên dự án phần mềm")
    args = parser.parse_args(argv)

    factory = AgentFactory(Path(__file__).parent.parent.parent)

    if args.models:
        matrix = factory.model_router.get_allocation_matrix()
        table = Table(
            title="Ma Trận Phân Bổ Mô Hình AI & Tối Ưu Chi Phí Token (Google Antigravity 2.0)",
            border_style="cyan",
        )
        table.add_column("Sub-Team (@mention)", style="bold yellow")
        table.add_column("Vai Trò (Role)", style="white")
        table.add_column("Tầng (Tier)", style="bold cyan")
        table.add_column("Mô Hình Gán (Model ID)", style="bold green")
        table.add_column("Hệ Số Chi Phí", style="magenta")
        table.add_column("Tác Vụ Trọng Tâm & Lý Do Phân Bổ", style="dim")
        for row in matrix:
            table.add_row(
                row["mention"],
                row["role"],
                row["tier"],
                row["model_id"],
                row["cost_factor"],
                row["desc"],
            )
        console.print(table)
    elif args.list:
        subteams = factory.list_subteams()
        table = Table(
            title="Danh Sách Native Sub-Teams Antigravity 2.0 (.agent/agents)",
            border_style="cyan",
        )
        table.add_column("Tên Sub-Team (@mention)", style="bold yellow")
        table.add_column("Vai Trò (Role)", style="green")
        table.add_column("Tầng (Tier)", style="bold cyan")
        table.add_column("Mô Hình Gán (Model ID)", style="bold green")
        table.add_column("Mô Tả & Kỹ Năng", style="white")
        for st in subteams:
            table.add_row(
                f"@{st['name']}",
                st["role"],
                st["tier"],
                st["model_id"],
                st["description"],
            )
        console.print(table)
    elif args.subteam and args.prompt:

        async def run_dispatch():
            agent = factory.get_subteam(args.subteam, subagent_role=args.role)
            role_info = (
                f" | Role: [bold magenta]{args.role}[/bold magenta]"
                if args.role
                else ""
            )
            console.print(
                Panel(
                    f"[bold cyan]Triệu hồi Native Sub-Team:[/bold cyan] [bold yellow]@{args.subteam}[/bold yellow]{role_info}\n"
                    f"[bold]Dự án:[/bold] {args.project}\n"
                    f"[bold]Chỉ thị:[/bold] {args.prompt}\n"
                    f"[bold]Mô hình nhận thức:[/bold] [bold green]{agent.model}[/bold green] (Tier: [bold cyan]{agent.model_tier.upper()}[/bold cyan])",
                    title="Google Antigravity 2.0 Subagent Execution Canvas",
                    border_style="green",
                )
            )
            full_prompt = f"Dự án: {args.project}\n\n{args.prompt}"
            async with agent:
                resp = await agent.chat(full_prompt)
                txt = await resp.text()
                struct = await resp.structured_output()
                console.print(
                    Panel(
                        txt,
                        title=f"[bold green]Phản Hồi Từ @{args.subteam}[/bold green]",
                        border_style="cyan",
                    )
                )
                if struct:
                    console.print(
                        f"[bold yellow]Structured Output (Model: {struct.__class__.__name__}):[/bold yellow]"
                    )
                    console.print(struct)

        asyncio.run(run_dispatch())
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
