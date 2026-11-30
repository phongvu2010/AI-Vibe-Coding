#!/usr/bin/env python3
"""
register_agents.py — Quản lý & Xác thực Định nghĩa Subagents Antigravity 2.0
Thuộc hệ thống AI-Vibe-Coding (Antigravity 2.0).

Chức năng:
1. Quét toàn bộ các file đặc tả tác tử trong .agent/agents/*.md.
2. Kiểm tra tính hợp lệ của YAML frontmatter (name, description, model, tools).
3. Xuất danh sách payload chuẩn hóa cho Tech Lead sử dụng với define_subagent hoặc invoke_subagent.
4. Tương thích hoàn toàn với kiến trúc 5 Sub-Teams (15 Subagents chuyên trách + 5 Squad Orchestrators).

Cách sử dụng:
    python3 scripts/register_agents.py --list
    python3 scripts/register_agents.py --validate
    python3 scripts/register_agents.py --export-json
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

# Đảm bảo console UTF-8
if (
    hasattr(sys.stdout, "reconfigure")
    and sys.stdout.encoding
    and sys.stdout.encoding.lower() != "utf-8"
):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT_DIR = Path(__file__).resolve().parent.parent
AGENTS_DIR = ROOT_DIR / ".agent" / "agents"


def get_available_mcp_servers() -> list[dict[str, Any]]:
    """Phát hiện các MCP Servers khả dụng trong Antigravity 2.0 (~/.gemini/antigravity/mcp)."""
    import os

    mcp_dirs = [
        Path(os.path.expanduser("~/.gemini/antigravity/mcp")),
        ROOT_DIR / ".gemini" / "antigravity" / "mcp",
    ]
    available_mcps = []
    for mcp_root in mcp_dirs:
        if mcp_root.exists() and mcp_root.is_dir():
            for d in mcp_root.iterdir():
                if d.is_dir() and not d.name.startswith("."):
                    tools = [t.stem for t in d.glob("*.json")]
                    available_mcps.append(
                        {
                            "name": d.name,
                            "path": str(d),
                            "tools": tools,
                        }
                    )
    return available_mcps


def parse_agent_markdown(file_path: Path) -> dict[str, Any] | None:
    """Phân tích cú pháp Markdown có chứa YAML Frontmatter."""
    try:
        content = file_path.read_text(encoding="utf-8")
    except Exception as e:
        print(f"❌ Lỗi đọc file {file_path.name}: {e}")
        return None

    pattern = r"^---\s*\n(.*?)\n---\s*\n(.*)$"
    match = re.match(pattern, content, re.DOTALL)
    if not match:
        return None

    raw_frontmatter, body = match.group(1), match.group(2).strip()
    data: dict[str, Any] = {}

    try:
        import yaml

        parsed_yaml = yaml.safe_load(raw_frontmatter)
        if isinstance(parsed_yaml, dict):
            data = parsed_yaml
    except Exception:
        data = {}

    if not data:
        # Fallback thủ công nếu môi trường chưa cài PyYAML
        current_list: list[str] | None = None
        current_key: str | None = None
        for line in raw_frontmatter.splitlines():
            line_str = line.strip()
            if not line_str or line_str.startswith("#"):
                continue

            if line_str.endswith(":") and not line_str.startswith("- "):
                current_key = line_str[:-1].strip()
                current_list = []
                data[current_key] = current_list
                continue
            if line_str.startswith("- ") and current_list is not None:
                current_list.append(line_str[2:].strip().strip("'\""))
                continue
            current_list = None
            current_key = None

            if ":" in line_str:
                key, val = line_str.split(":", 1)
                data[key.strip()] = val.strip().strip("'\"")

    data.setdefault("tools", [])
    data.setdefault("skills", [])
    data.setdefault("mcp_servers", [])
    data["system_prompt"] = body
    data["file_path"] = str(file_path.relative_to(ROOT_DIR))
    return data


def load_all_agents() -> list[dict[str, Any]]:
    """Tải và sắp xếp toàn bộ danh sách tác tử."""
    if not AGENTS_DIR.exists():
        return []

    agents = []
    for file in sorted(AGENTS_DIR.glob("*.md")):
        parsed = parse_agent_markdown(file)
        if parsed and "name" in parsed:
            agents.append(parsed)
    return agents


def validate_agents(agents: list[dict[str, Any]]) -> bool:
    """Xác thực tính toàn vẹn của danh sách tác tử."""
    print("=" * 72)
    print(
        f"🔍 [AGENT VALIDATOR] Đang kiểm tra {len(agents)} Subagent Specs trong .agent/agents/..."
    )
    print("=" * 72)

    valid_models = {"pro", "flash", "flash_lite", "inherit"}
    all_ok = True

    # Nạp SSOT từ config/model_router.yaml và verify_ownership.py để đối chiếu chéo
    router_alloc: dict[str, Any] = {}
    router_path = ROOT_DIR / "config" / "model_router.yaml"
    if router_path.exists():
        try:
            import yaml

            router_cfg = yaml.safe_load(router_path.read_text(encoding="utf-8")) or {}
            router_alloc = router_cfg.get("agents_allocation", {})
        except Exception:
            router_alloc = {}

    ownership_agents: set[str] = set()
    try:
        from verify_ownership import AGENT_OWNERSHIP_RULES

        ownership_agents = set(AGENT_OWNERSHIP_RULES.keys())
    except ImportError:
        try:
            from scripts.verify_ownership import AGENT_OWNERSHIP_RULES

            ownership_agents = set(AGENT_OWNERSHIP_RULES.keys())
        except ImportError:
            ownership_agents = set()

    for ag in agents:
        name = ag.get("name", "Unknown")
        model = ag.get("model", "inherit")
        desc = ag.get("description", "")
        prompt = ag.get("system_prompt", "")

        errors = []
        if not desc:
            errors.append("Thiếu trường 'description'")
        if model not in valid_models:
            errors.append(f"Model tier '{model}' không hợp lệ (hợp lệ: {valid_models})")
        if len(prompt) < 50:
            errors.append("System prompt quá ngắn (< 50 ký tự)")
        if router_alloc:
            if name not in router_alloc:
                errors.append(
                    "Chưa khai báo trong config/model_router.yaml (agents_allocation)"
                )
            elif router_alloc[name].get("tier") != model:
                errors.append(
                    f"Lệch tier với model_router.yaml: spec='{model}' vs router='{router_alloc[name].get('tier')}'"
                )
        if ownership_agents and name not in ownership_agents:
            errors.append(
                "Chưa khai báo trong scripts/verify_ownership.py (AGENT_OWNERSHIP_RULES)"
            )

        if errors:
            print(f"❌ [{name}]: {', '.join(errors)}")
            all_ok = False
        else:
            tier_badge = f"[{model.upper():<10}]"
            is_squad = "squad" in name
            tag = "📦 SQUAD" if is_squad else "👤 AGENT"
            print(f"✅ {tier_badge} {tag:<8} : {name:<20} ({ag['file_path']})")

    print("=" * 72)
    mcps = get_available_mcp_servers()
    if mcps:
        print(
            f"🔌 [MCP DISCOVERY] Tìm thấy {len(mcps)} MCP Servers khả dụng trong Antigravity 2.0:"
        )
        for m in mcps:
            tools_str = ", ".join(m["tools"][:5]) + (
                f" (+{len(m['tools'])-5} tools)" if len(m["tools"]) > 5 else ""
            )
            print(f"   • {m['name']:<35} : [{tools_str}]")
        print("=" * 72)

    if all_ok:
        print(
            f"🎉 [VALIDATION PASSED] Toàn bộ {len(agents)} subagent specs đạt chuẩn Antigravity 2.0!"
        )
    else:
        print("⚠️ Phát hiện lỗi trong cấu hình tác tử. Vui lòng khắc phục.")
    print("=" * 72)
    return all_ok


LEAN_CORE_AGENTS = {
    "lead-ba",
    "tech-planner",
    "db-dev",
    "backend-dev",
    "frontend-dev",
    "qa-tester",
    "code-reviewer",
    "fast-track-squad",
}


def list_agents(agents: list[dict[str, Any]], lean_only: bool = False) -> None:
    title = (
        "⚡ ĐỘI NGŨ TINH GỌN LEAN MATRIX (7 CORE AGENTS + FAST-TRACK):"
        if lean_only
        else "🏛️ DANH SÁCH SUBAGENTS & SQUADS (AI-VIBE-CODING):"
    )
    print(f"\n{title}")
    print("-" * 78)
    print(f"{'Tên Tác Tử':<20} | {'Mode':<11} | {'Tier':<8} | {'Mô Tả & Trách Nhiệm'}")
    print("-" * 78)
    for ag in agents:
        name = ag.get("name", "")
        if lean_only and name not in LEAN_CORE_AGENTS:
            continue
        model = ag.get("model", "inherit")
        desc = ag.get("description", "")
        if len(desc) > 42:
            desc = desc[:39] + "..."
        mode_tag = "⚡ LEAN CORE" if name in LEAN_CORE_AGENTS else "🏢 ENTERPRISE"
        print(f"{name:<20} | {mode_tag:<11} | {model:<8} | {desc}")
    print("-" * 78)
    if not lean_only:
        print("💡 Chạy 'python scripts/register_agents.py --list --lean' để chỉ xem 7 Core Agents.")


def main():
    parser = argparse.ArgumentParser(
        description="Quản lý & xác thực Subagents trên Antigravity 2.0"
    )
    parser.add_argument(
        "--list", action="store_true", help="Liệt kê danh sách subagents"
    )
    parser.add_argument(
        "--lean", action="store_true", help="Chỉ hiển thị đội ngũ tinh gọn (Lean Core)"
    )
    parser.add_argument(
        "--validate", action="store_true", help="Kiểm tra tính hợp lệ của specs"
    )
    parser.add_argument(
        "--export-json",
        action="store_true",
        help="Xuất danh sách JSON cho define_subagent",
    )

    args = parser.parse_args()
    agents = load_all_agents()

    if not agents:
        print("❌ Không tìm thấy file tác tử nào trong .agent/agents/")
        sys.exit(1)

    if args.list or args.lean:
        list_agents(agents, lean_only=args.lean)
    elif args.export_json:
        payload = [
            {
                "name": ag["name"],
                "description": ag.get("description", ""),
                "system_prompt": ag.get("system_prompt", ""),
                "enable_write_tools": "write_to_file" in ag.get("tools", []),
                "enable_mcp_tools": True,
                "enable_subagent_tools": "invoke_subagent" in ag.get("tools", [])
                or "squad" in ag["name"],
            }
            for ag in agents
        ]
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        # Mặc định là validate
        ok = validate_agents(agents)
        sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
