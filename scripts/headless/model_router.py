#!/usr/bin/env python3
"""
model_router.py — Single Source of Truth cho Bộ Định Tuyến Mô Hình AI (ModelRouter).
Thuộc hệ thống AI-Vibe-Coding (Antigravity 2.0 & Gemini API).

Thay thế các bản sao ModelRouter trùng lặp trước đây trong `agent_factory.py` và `agent_dispatcher.py`.
"""

import os
from pathlib import Path
from typing import Any

import yaml

try:
    from rich.console import Console
    from rich.table import Table

    _console: Console | None = Console()
    _HAS_RICH = True
except ImportError:
    _console = None
    _HAS_RICH = False

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DEFAULT_ROUTER_CONFIG = BASE_DIR / "config" / "model_router.yaml"


class ModelRouter:
    """Bộ định tuyến và phân bổ mô hình AI (Model Router & Cost Allocator).

    Tối ưu hóa chi phí token và hiệu năng nhận thức trên Google Antigravity 2.0 & Gemini API:
    - Tier PRO: Kiến trúc phân tầng Clean Architecture, STRIDE Threat Modeling, OWASP Audit, Code Review.
    - Tier FLASH: Bóc tách PRD, User Stories (Gherkin), UI Components, DAG Backlog, PyTest runner, Auto-Healing.
    - Tier FLASH-LITE: UAT Checklist, User Manual, Release Manifest, Dockerfile template, Secret scanning.
    """

    ALIAS_MAP = {
        "ba": "lead-ba",
        "lead_ba": "lead-ba",
        "planner": "tech-planner",
        "tech_planner": "tech-planner",
        "reviewer": "code-reviewer",
        "code_reviewer": "code-reviewer",
        "tester": "qa-tester",
        "qa_tester": "qa-tester",
        "architect": "system-architect",
        "system_architect": "system-architect",
        "security": "security-architect",
        "security_architect": "security-architect",
        "frontend": "frontend-dev",
        "frontend_dev": "frontend-dev",
        "backend": "backend-dev",
        "backend_dev": "backend-dev",
        "db": "db-dev",
        "db_dev": "db-dev",
        "devops": "devops-engineer",
        "devops_engineer": "devops-engineer",
        "writer": "tech-writer",
        "tech_writer": "tech-writer",
        "release": "release-engineer",
        "release_engineer": "release-engineer",
        "handover": "handover-lead",
        "handover_lead": "handover-lead",
        "account_lead": "account-lead",
        # Legacy aliases (Python CLI Runner / Fast-Track) -> Canonical Antigravity 2.0 IDs
        "backend_engineer": "backend-dev",
        "frontend_engineer": "frontend-dev",
        "qa_automation": "qa-tester",
        "producer_remy": "account-lead",
        "dev_sage": "backend-dev",
        "dev_nova": "frontend-dev",
        "dev_milo": "qa-tester",
        "qa_ivy": "qa-tester",
    }

    def __init__(self, config_path: Path | None = None):
        self.config_path = config_path or DEFAULT_ROUTER_CONFIG
        self.config: dict[str, Any] = {}
        if self.config_path and self.config_path.exists():
            try:
                with open(self.config_path, encoding="utf-8") as f:
                    self.config = yaml.safe_load(f) or {}
            except Exception:
                self.config = {}

    def get_tier_model(self, tier: str) -> str:
        """Lấy tên model cho một tier ('pro', 'flash', 'flash_lite'), hỗ trợ nextgen_model và env override."""
        tier_clean = tier.lower().strip()
        if "pro" in tier_clean:
            tier_key = "pro"
        elif "lite" in tier_clean:
            tier_key = "flash_lite"
        elif "flash" in tier_clean:
            tier_key = "flash"
        else:
            tier_key = "flash"

        tier_config = self.config.get("tiers", {}).get(tier_key, {})
        env_key = (
            tier_config.get("env_override_key") or f"GEMINI_{tier_key.upper()}_MODEL"
        )

        use_nextgen = (
            os.getenv("USE_NEXTGEN_MODELS", "").lower() in ("1", "true", "yes")
            or os.getenv("GEMINI_MODEL_GENERATION", "").lower().strip() == "nextgen"
            or str(self.config.get("active_generation", "default")).lower().strip()
            == "nextgen"
        )

        if use_nextgen and tier_config.get("nextgen_model"):
            default_model = tier_config["nextgen_model"]
        else:
            default_model = (
                tier_config.get("default_model")
                or tier_config.get("model_name")
                or {
                    "pro": "gemini-2.5-pro",
                    "flash": "gemini-2.5-flash",
                    "flash_lite": "gemini-2.5-flash-lite",
                }.get(tier_key, "gemini-2.5-flash")
            )

        return os.getenv(env_key, default_model)

    def get_fallback_model(
        self, model_id: str, tier: str | None = None
    ) -> str | None:
        """Trả về default_model của tier nếu model_id hiện tại là nextgen_model hoặc khác default_model."""
        tier_clean = (tier or "").lower().strip()
        if not tier_clean or tier_clean == "custom":
            if "pro" in model_id.lower():
                tier_key = "pro"
            elif "lite" in model_id.lower():
                tier_key = "flash_lite"
            else:
                tier_key = "flash"
        elif "pro" in tier_clean:
            tier_key = "pro"
        elif "lite" in tier_clean:
            tier_key = "flash_lite"
        else:
            tier_key = "flash"

        tier_config = self.config.get("tiers", {}).get(tier_key, {})
        fallback = (
            tier_config.get("default_model")
            or tier_config.get("model_name")
            or {
                "pro": "gemini-2.5-pro",
                "flash": "gemini-2.5-flash",
                "flash_lite": "gemini-2.5-flash-lite",
            }.get(tier_key, "gemini-2.5-flash")
        )
        if fallback and fallback != model_id:
            return fallback
        return None

    def _canonicalize_team(self, team_name: str) -> tuple[str, str, str | None]:
        """Chuẩn hóa tên team/subteam về (canonical_team, default_tier, env_override_key)."""
        clean_team = team_name.lower().replace("-", "_").replace("@", "")
        if "discovery" in clean_team or "subteam_1" in clean_team:
            return "discovery_team", "flash", "DISCOVERY_MODEL"
        if "architecture" in clean_team or "subteam_2" in clean_team:
            return "architecture_team", "pro", "ARCHITECTURE_MODEL"
        if "engineering" in clean_team or "subteam_3" in clean_team:
            return "engineering_team", "pro", "ENGINEERING_MODEL"
        if "qa" in clean_team or "subteam_4" in clean_team or "quality" in clean_team:
            return "qa_team", "flash", "QA_MODEL"
        if (
            "release" in clean_team
            or "subteam_5" in clean_team
            or "handover" in clean_team
        ):
            return "release_team", "flash_lite", "RELEASE_MODEL"
        if (
            "fast_track" in clean_team
            or "ai_team_dev" in clean_team
            or "tactical" in clean_team
            or "subteam_6" in clean_team
        ):
            return "fast_track_team", "flash", "FAST_TRACK_MODEL"
        return clean_team, "flash", None

    def get_tier_for_team(self, team_name: str) -> str:
        """Lấy tier danh định cho một Sub-Team."""
        canonical_team, default_tier, _ = self._canonicalize_team(team_name)
        team_cfg = self.config.get("subteams", {}).get(canonical_team, {})
        return team_cfg.get("default_tier", default_tier)

    def get_tier_for_agent(self, agent_id: str) -> str:
        """Lấy tier danh định cho một Subagent."""
        clean_id = agent_id.lower().replace("@", "").strip()
        canonical_name = self.ALIAS_MAP.get(clean_id, clean_id)
        agents_alloc = self.config.get("agents_allocation", {})
        if canonical_name in agents_alloc:
            tier = agents_alloc[canonical_name].get("tier", "flash")
            return "pro" if tier == "inherit" else tier
        if clean_id in agents_alloc:
            tier = agents_alloc[clean_id].get("tier", "flash")
            return "pro" if tier == "inherit" else tier

        if any(k in clean_id for k in ["architect", "planner", "reviewer"]):
            return "pro"
        if any(k in clean_id for k in ["writer", "manifest", "scanner", "handover"]):
            return "flash_lite"
        return "flash"

    def get_model_for_agent(self, agent_name: str) -> tuple[str, str]:
        """Lấy (model_id, tier) cho một Subagent cụ thể, hỗ trợ override qua biến môi trường riêng."""
        clean_name = agent_name.lower().replace("@", "").strip()
        canonical_name = self.ALIAS_MAP.get(clean_name, clean_name)

        agent_cfg = (
            self.config.get("agents_allocation", {}).get(canonical_name)
            or self.config.get("agents", {}).get(canonical_name)
            or self.config.get("agents", {}).get(clean_name, {})
        )
        env_key = agent_cfg.get("env_override_key")
        if env_key and os.getenv(env_key):
            return os.getenv(env_key, ""), "custom"

        tier = agent_cfg.get("tier") or agent_cfg.get("default_tier", "flash")
        if tier == "inherit":
            tier = "pro"
        return self.get_tier_model(tier), tier

    def get_model_for_team(
        self, team_name: str, subagent_role: str | None = None
    ) -> tuple[str, str]:
        """Trả về tuple (model_id, tier) cho Sub-Team hoặc Subagent cụ thể."""
        if subagent_role:
            return self.get_model_for_agent(subagent_role)

        canonical_team, default_tier, team_env = self._canonicalize_team(team_name)
        if team_env and os.getenv(team_env):
            return os.getenv(team_env, ""), "custom"

        squad_map = {
            "discovery_team": "discovery-squad",
            "architecture_team": "architecture-squad",
            "engineering_team": "dev-squad",
            "qa_team": "qa-squad",
            "release_team": "release-squad",
            "fast_track_team": "fast-track-squad",
        }
        squad_id = squad_map.get(canonical_team)
        if squad_id and squad_id in self.config.get("agents_allocation", {}):
            return self.get_model_for_agent(squad_id)

        team_cfg = self.config.get("subteams", {}).get(canonical_team, {})
        target_tier = team_cfg.get("default_tier", default_tier)
        return self.get_tier_model(target_tier), target_tier

    def get_allocation_matrix(self) -> list[dict[str, Any]]:
        """Trả về ma trận phân bổ toàn diện để hiển thị CLI & tài liệu."""
        matrix = []
        teams_data = [
            (
                "discovery_team",
                "@discovery_team",
                "Product Discovery & Requirements",
                "flash",
                "PRD SMART, User Stories (Gherkin), Clarification Q&A",
            ),
            (
                "architecture_team",
                "@architecture_team",
                "System & Security Architecture",
                "pro",
                "Clean Arch 5 tầng, ERD, OpenAPI 3.0.3, STRIDE Matrix",
            ),
            (
                "engineering_team",
                "@engineering_team",
                "Core Engineering & Implementation",
                "pro",
                "FastAPI Clean Arch, SQLAlchemy 2.0 ORM, UI Screens",
            ),
            (
                "qa_team",
                "@qa_team",
                "Quality Assurance & Security Audit",
                "flash",
                "Triple-Verification PyTest/Alembic, OWASP Audit, Auto-Healing",
            ),
            (
                "release_team",
                "@release_team",
                "Release & Client Handover",
                "flash_lite",
                "UAT Checklist, User Manual, Release Manifest (.zip)",
            ),
            (
                "fast_track_team",
                "@fast_track_team",
                "Tactical Agile Dev Team (AI Team Dev)",
                "flash",
                "Task Scoping, Nova/Sage/Milo Implementation, Ivy QA Verification",
            ),
        ]
        for team_key, mention, role, _, desc in teams_data:
            model_id, tier = self.get_model_for_team(team_key)
            cost_factor = (
                self.config.get("tiers", {})
                .get(tier, {})
                .get("relative_cost_factor", 1.0)
            )
            tier_display = (
                "PRO (HYBRID)" if team_key == "engineering_team" else tier.upper()
            )
            matrix.append(
                {
                    "team_key": team_key,
                    "mention": mention,
                    "role": role,
                    "tier": tier_display,
                    "model_id": model_id,
                    "desc": desc,
                    "cost_factor": f"{cost_factor}x",
                }
            )
        return matrix

    def print_matrix(self) -> None:
        """Hiển thị bảng ma trận phân bổ mô hình và chi phí tương đối."""
        if _HAS_RICH and _console:
            table = Table(
                title="🤖 Ma Trận Phân Bổ Mô Hình & Tối Ưu Chi Phí (AI-Vibe-Coding)",
                border_style="cyan",
            )
            table.add_column("Tier", style="bold magenta")
            table.add_column("Mô hình mặc định", style="green")
            table.add_column("Next-Gen Model", style="yellow")
            table.add_column("Chi phí tương đối", style="cyan")
            table.add_column("Tác vụ tiêu biểu", style="white")

            for tier, info in self.config.get("tiers", {}).items():
                tasks = "\n".join(f"• {t}" for t in info.get("target_tasks", [])[:3])
                table.add_row(
                    tier.upper(),
                    info.get("model_name", "N/A"),
                    info.get("nextgen_model", "N/A"),
                    f"{info.get('relative_cost_factor', 1.0)}x",
                    tasks,
                )
            _console.print(table)
        else:
            print("Ma Trận Phân Bổ Mô Hình (Model Router):")
            for tier, info in self.config.get("tiers", {}).items():
                print(
                    f"  [{tier.upper()}] Model: {info.get('default_model', info.get('model_name'))} ({info.get('relative_cost_factor')}x)"
                )
