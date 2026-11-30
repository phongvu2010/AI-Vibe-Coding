#!/usr/bin/env python3
"""
hook_dispatcher.py — Trình Điều Phối Hook Đa Nền Tảng (Cross-Platform Hook Dispatcher).
Thuộc hệ thống AI-Vibe-Coding (Antigravity 2.0).

Chức năng:
1. Thực thi các hooks trong .agent/hooks.json độc lập với hệ điều hành (Windows PowerShell/cmd, macOS/Linux).
2. Loại bỏ hoàn toàn sự phụ thuộc vào shell 'sh -c', chạy trực tiếp bằng Python native.
3. Hỗ trợ các hành động:
   - post-tool-audit: Gọi trực tiếp verify_ownership.run_hook_guard() trong <15ms.
   - guardrails-reminder: Xuất thông điệp nhắc nhở 5 tầng Clean Architecture & 5 UI states.
   - checkpoint-reminder: Xuất thông điệp nhắc nhở đồng bộ SDLC SQLite checkpoint.
   - post-command-audit: Xuất audit trail sau khi thực thi lệnh run_command.
"""

import argparse
import json
import sys
from pathlib import Path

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

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))


def dispatch_post_tool_audit() -> int:
    """Kiểm tra nhanh quyền sở hữu mã nguồn và rò rỉ secret sau mỗi tool write/edit."""
    try:
        from scripts.verify_ownership import run_hook_guard

        res = run_hook_guard(ROOT_DIR)
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("passed", True) else 1
    except Exception as e:
        err_payload = {
            "passed": False,
            "error": f"Lỗi thực thi hook post-tool-audit: {e}",
            "agent_checked": "hook_dispatcher",
        }
        print(json.dumps(err_payload, ensure_ascii=False))
        return 1


def dispatch_guardrails_reminder() -> int:
    """Xuất ephemeralMessage nhắc nhở quy chuẩn kiến trúc và UI states."""
    payload = {
        "injectSteps": [
            {
                "ephemeralMessage": (
                    "[VIBE CODING GUARDRAILS] Adhere to Clean Architecture 5 layers "
                    "(models->schemas->repos->services->routers), strict snake_case across all layers, "
                    "Zero Hardcoded Secrets, and 5 UI states (loading, empty, error, success, default)."
                )
            }
        ]
    }
    print(json.dumps(payload, ensure_ascii=False))
    return 0


def dispatch_checkpoint_reminder() -> int:
    """Xuất ephemeralMessage nhắc nhở lưu checkpoint SDLC."""
    payload = {
        "injectSteps": [
            {
                "ephemeralMessage": (
                    "[CHECKPOINT REMINDER] Remember to run make sync or python scripts/sync_state.py "
                    "after source code modifications to persist updates into SDLC SQLite checkpoints."
                )
            }
        ]
    }
    print(json.dumps(payload, ensure_ascii=False))
    return 0


def dispatch_post_command_audit() -> int:
    """Xuất thông điệp kiểm toán lệnh thực thi."""
    payload = {"audit": "Command executed. State synchronizer and audit trail active."}
    print(json.dumps(payload, ensure_ascii=False))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="AI-Vibe-Coding Cross-Platform Hook Dispatcher"
    )
    parser.add_argument(
        "--action",
        required=True,
        choices=[
            "post-tool-audit",
            "guardrails-reminder",
            "checkpoint-reminder",
            "post-command-audit",
        ],
        help="Tên hành động hook cần kích hoạt",
    )
    args = parser.parse_args()

    if args.action == "post-tool-audit":
        return dispatch_post_tool_audit()
    elif args.action == "guardrails-reminder":
        return dispatch_guardrails_reminder()
    elif args.action == "checkpoint-reminder":
        return dispatch_checkpoint_reminder()
    elif args.action == "post-command-audit":
        return dispatch_post_command_audit()

    return 0


if __name__ == "__main__":
    sys.exit(main())
