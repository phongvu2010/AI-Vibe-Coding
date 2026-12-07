#!/usr/bin/env python3
"""
vibe.py — Trình Điều Khiển Dòng Lệnh Hợp Nhất (AI-Vibe-Coding Unified CLI)
Chuyển hóa môi trường Antigravity 2.0 thành một công ty phần mềm AI vận hành 1-chạm.

Cách sử dụng:
    vibe                  : Mở bảng điều khiển tổng quan và trợ giúp trực quan
    vibe dev              : Khởi động hệ thống phát triển Fullstack (FastAPI + Web)
    vibe test             : Kích hoạt toàn diện Bộ kiểm thử tự động 5 tầng (Smoke Test)
    vibe task / fast-track: Kiểm tra nhanh cho Tactical Fast-Track Squad (Contracts + Test)
    vibe doctor           : Kiểm tra sức khỏe môi trường & Gate 3 readiness
    vibe contract         : Kiểm tra và đối chiếu đồng bộ Hợp đồng Dữ liệu Đa tầng (AST)
    vibe migrations       : Kiểm tra toàn vẹn đồ thị Alembic Migration DAG
    vibe agents           : Xác thực toàn bộ 21 Subagent specs (.agent/agents/)
    vibe fix-env          : Sửa lỗi shebang đường dẫn môi trường ảo .venv
    vibe status           : Kiểm tra trạng thái sức khỏe, Checkpoint và Model Routing
    vibe checkpoint       : Quản lý lưu, xem hoặc khôi phục Checkpoint SDLC
    vibe resume           : Xem vị trí dừng và hướng dẫn tiếp tục phiên làm việc
    vibe ts-check         : Thẩm định tĩnh TypeScript Air-Gapped (Zero any)
    vibe telemetry        : Báo cáo chi phí token & tỷ lệ tiết kiệm theo Model Tiers
    vibe release          : Đóng gói bản phát hành (.zip, checksum, UAT, Manual)
"""

import os
import platform
import subprocess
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

ROOT_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = ROOT_DIR / "scripts"

try:
    from rich.console import Console
    from rich.table import Table

    console = Console()
    HAS_RICH = True
except ImportError:
    HAS_RICH = False
    console = None


def get_python_bin() -> str:
    """Tự động phát hiện Python trong virtualenv."""
    is_windows = platform.system() == "Windows"
    rel_path = "Scripts/python.exe" if is_windows else "bin/python"
    candidate = ROOT_DIR / ".venv" / rel_path
    return str(candidate) if candidate.exists() else sys.executable


def run_script(script_name: str, args: list[str] = None) -> int:
    """Thực thi một script Python trong scripts/ với virtualenv hiện tại."""
    python_bin = get_python_bin()
    target_script = SCRIPTS_DIR / script_name
    if not target_script.exists():
        target_script = ROOT_DIR / script_name

    cmd = [python_bin, str(target_script)] + (args or [])

    env = os.environ.copy()
    src_path = str(ROOT_DIR / "src")
    existing_pythonpath = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = (
        f"{src_path}{os.pathsep}{existing_pythonpath}"
        if existing_pythonpath
        else src_path
    )

    try:
        res = subprocess.run(cmd, cwd=str(ROOT_DIR), env=env)
        return res.returncode
    except KeyboardInterrupt:
        print("\n🛑 Tiến trình bị gián đoạn bởi người dùng.")
        return 130


def show_dashboard():
    """Hiển thị Dashboard chỉ huy trực quan."""
    if HAS_RICH:
        banner = """[bold cyan]
   █████╗ ██╗      ██╗   ██╗██╗██████╗ ███████╗     ██████╗ ██████╗ ██████╗ ██╗███╗   ██╗ ██████╗
  ██╔══██╗██║      ██║   ██║██║██╔══██╗██╔════╝    ██╔════╝██╔═══██╗██╔══██╗██║████╗  ██║██╔════╝
  ███████║██║█████╗██║   ██║██║██████╔╝█████╗      ██║     ██║   ██║██║  ██║██║██╔██╗ ██║██║  ███╗
  ██╔══██║██║╚════╝╚██╗ ██╔╝██║██╔══██╗██╔══╝      ██║     ██║   ██║██║  ██║██║██║╚██╗██║██║   ██║
  ██║  ██║██║       ╚████╔╝ ██║██████╔╝███████╗    ╚██████╗╚██████╔╝██████╔╝██║██║ ╚████║╚██████╔╝
  ╚═╝  ╚═╝╚═╝        ╚═══╝  ╚═╝╚═════╝ ╚══════╝     ╚═════╝ ╚═════╝ ╚═════╝ ╚═╝╚═╝  ╚═══╝ ╚═════╝
        [/bold cyan]
        [bold green]Hệ Thống Công Ty Phần Mềm AI Toàn Năng trên Nền Tảng Antigravity 2.0[/bold green]
        """
        console.print(banner)

        table = Table(
            title="Danh Sách Lệnh Thao Tác Nhanh (Unified Vibe CLI)",
            border_style="cyan",
        )
        table.add_column("Lệnh thực thi", style="bold yellow", width=28)
        table.add_column("Mô tả chức năng", style="white")
        table.add_column("Cơ chế bảo vệ / Sub-Team", style="green")

        table.add_row(
            "vibe dev",
            "Khởi chạy toàn bộ hệ thống phát triển Fullstack",
            "FastAPI :8000 + Web :3000",
        )
        table.add_row(
            "vibe test",
            "Kiểm thử tự động 5 tầng 1-chạm (Smoke Test)",
            "Ruff + Contract + Alembic + Pytest + TS",
        )
        table.add_row(
            "vibe task / fast-track",
            "Kiểm tra nhanh cho Tactical Fast-Track Squad",
            "Contracts + Linter + Pytest",
        )
        table.add_row(
            "vibe doctor",
            "Kiểm tra sức khỏe môi trường & Gate 3 readiness",
            "Python / Node / .venv / .env / Docker",
        )
        table.add_row(
            "vibe contract",
            "Xác thực và đối chiếu Hợp đồng Dữ liệu Đa tầng",
            "AST Cross-Layer Matching (100% snake_case)",
        )
        table.add_row(
            "vibe migrations",
            "Kiểm tra toàn vẹn đồ thị Alembic Migration",
            "DAG & Zero Schema Drift",
        )
        table.add_row(
            "vibe install-fe",
            "Cài đặt npm dependencies cho Web Frontend (src/frontend)",
            "Web Client Package Installer",
        )
        table.add_row(
            "vibe agents [--lean]",
            "Xác thực specs hoặc xem Đội ngũ Tinh gọn (7 Core Agents)",
            "Antigravity 2.0 Registry Validator",
        )
        table.add_row(
            "vibe fix-env",
            "Tự động sửa shebang đường dẫn môi trường .venv",
            "Cross-Platform Relocation Fixer",
        )
        table.add_row(
            "vibe resume",
            "Xem hướng dẫn tiếp tục phiên làm việc & mẹo quản lý context",
            "SDLC Session Resume & Playbook",
        )
        table.add_row(
            "vibe checkpoint",
            "Quản lý lưu, xem hoặc khôi phục Checkpoint SDLC",
            "Phase Checkpoints & Code Snapshots",
        )
        table.add_row(
            "vibe ts-check",
            "Thẩm định tĩnh TypeScript Air-Gapped (Zero any, imports)",
            "Offline Static TS & Contract Validator",
        )
        table.add_row(
            "vibe mocks",
            "Tự động sinh TypeScript Mock Fixtures từ OpenAPI spec",
            "Wave 1 Mock Generator & Server",
        )
        table.add_row(
            "vibe telemetry",
            "Báo cáo chi phí token & tỷ lệ tiết kiệm theo Model Tiers",
            "Token Economics & Cost Optimizer",
        )
        table.add_row(
            "vibe clean",
            "Dọn dẹp triệt để cache, .pyc, coverage, egg-info và tệp tạm",
            "Workspace Hygiene & Artifact Purge",
        )
        table.add_row(
            "vibe status",
            "Xem sức khỏe dự án, Checkpoints & Model Tiers",
            "State Synchronizer & Verification Trail",
        )

        console.print(table)
        console.print(
            "\n[dim]💡 Mẹo: Bạn cũng có thể dùng `make <target>` (hoặc `make ci`).[/dim]\n"
        )
    else:
        print(
            "========================================================================"
        )
        print(
            "                 AI-VIBE-CODING UNIFIED COMMAND LINE                    "
        )
        print(
            "========================================================================"
        )
        print("  vibe dev              : Khởi chạy toàn bộ hệ thống Fullstack")
        print("  vibe doctor           : Kiểm tra môi trường & Gate 3 readiness")
        print("  vibe test             : Kiểm thử tự động 5 tầng 1-chạm (Smoke Test)")
        print("  vibe task             : Kiểm tra nhanh cho Fast-Track Squad (Contracts + Test)")
        print("  vibe contract         : Kiểm tra đối chiếu Hợp đồng Dữ liệu Đa tầng")
        print("  vibe migrations       : Kiểm tra toàn vẹn Alembic Migration DAG")
        print("  vibe agents           : Xác thực toàn bộ 21 Subagent specs")
        print("  vibe fix-env          : Sửa lỗi shebang đường dẫn .venv")
        print("  vibe resume           : Hướng dẫn tiếp tục phiên làm việc & Context Hygiene")
        print("  vibe checkpoint       : Quản lý lưu/khôi phục Checkpoints SDLC")
        print("  vibe ts-check         : Thẩm định tĩnh TypeScript Air-Gapped (Zero any)")
        print("  vibe clean            : Dọn dẹp triệt để cache, .pyc, coverage, tệp tạm")
        print("  vibe status           : Xem sức khỏe dự án & Checkpoints")
        print(
            "========================================================================\n"
        )


def main():
    if len(sys.argv) <= 1 or sys.argv[1].lower() in ["help", "-h", "--help"]:
        show_dashboard()
        return 0

    command = sys.argv[1].lower()
    extra_args = sys.argv[2:]

    if command == "dev":
        return run_script("start_dev.py", extra_args)

    elif command in ["task", "fast-track"]:
        print("⚡ [FAST-TRACK] Đang kiểm tra nhanh cú pháp, hợp đồng dữ liệu và bộ test...")
        ret = run_script("verify_contracts.py")
        if ret != 0:
            return ret
        return run_script("smoke_test.py", extra_args)

    elif command in ["doctor", "check-env"]:
        return run_script("doctor.py", extra_args)

    elif command in ["test", "smoke"]:
        return run_script("smoke_test.py", extra_args)

    elif command in ["contract", "contracts", "verify-contracts"]:
        return run_script("verify_contracts.py", extra_args)

    elif command in ["migrations", "verify-migrations"]:
        return run_script("verify_migrations.py", extra_args)

    elif command in ["ownership", "verify-ownership"]:
        return run_script("verify_ownership.py", extra_args)

    elif command in ["install-fe", "install-frontend", "setup-frontend"]:
        npm_cmd = "npm.cmd" if platform.system() == "Windows" else "npm"
        print("📦 Đang cài đặt dependencies cho Web Frontend (npm install)...")
        res = subprocess.run([npm_cmd, "--prefix", "src/frontend", "install"] + extra_args, cwd=str(ROOT_DIR))
        return res.returncode

    elif command in ["install-mobile", "setup-mobile-deps"]:
        npm_cmd = "npm.cmd" if platform.system() == "Windows" else "npm"
        print("📦 Đang cài đặt dependencies cho Mobile App (npm install)...")
        res = subprocess.run([npm_cmd, "--prefix", "src/mobile", "install"] + extra_args, cwd=str(ROOT_DIR))
        return res.returncode

    elif command in ["install-all"]:
        npm_cmd = "npm.cmd" if platform.system() == "Windows" else "npm"
        print("📦 Đang cài đặt dependencies cho toàn bộ Web Frontend & Mobile App...")
        r1 = subprocess.run([npm_cmd, "--prefix", "src/frontend", "install"], cwd=str(ROOT_DIR))
        r2 = subprocess.run([npm_cmd, "--prefix", "src/mobile", "install"], cwd=str(ROOT_DIR))
        return r1.returncode or r2.returncode

    elif command in ["agents", "agents-check", "agents-list"]:
        if any(arg in extra_args for arg in ["--list", "--lean", "--export-json"]):
            return run_script("register_agents.py", extra_args)
        return run_script("register_agents.py", ["--validate"] + extra_args)

    elif command in ["fix-env", "fix_venv"]:
        return run_script("fix_venv.py", extra_args)

    elif command in ["status", "check"]:
        return run_script("sync_state.py", ["--check-only"] + extra_args)

    elif command in ["sync"]:
        return run_script("sync_state.py", extra_args)

    elif command in ["bundle", "release"]:
        return run_script("bundle_release.py", extra_args)

    elif command in ["resume"]:
        return run_script("checkpoint.py", ["resume"] + extra_args)

    elif command in ["checkpoint", "checkpoints"]:
        return run_script("checkpoint.py", extra_args)

    elif command in ["snapshot", "snapshots"]:
        return run_script("checkpoint.py", ["snapshot"] + extra_args)

    elif command in ["ts-check", "ts", "typecheck-offline"]:
        return run_script("verify_typescript_offline.py", extra_args)

    elif command in ["mocks", "generate-mocks", "mock"]:
        return run_script("generate_mocks.py", extra_args)

    elif command in ["openapi", "export-openapi"]:
        return run_script("generate_openapi.py", extra_args)

    elif command in ["telemetry", "cost", "tokens"]:
        return run_script("telemetry.py", extra_args)

    elif command in ["clean", "purge"]:
        import shutil

        print("🧹 [VIBE CLEAN] Đang dọn dẹp triệt để cache, tệp tạm và build artifacts...")
        cleaned = 0
        for p in ROOT_DIR.rglob("__pycache__"):
            if ".git" not in p.parts and ".venv" not in p.parts:
                shutil.rmtree(p, ignore_errors=True)
                cleaned += 1
        for name in [".pytest_cache", ".ruff_cache", "htmlcov", "build"]:
            for p in ROOT_DIR.rglob(name):
                if ".git" not in p.parts and ".venv" not in p.parts:
                    shutil.rmtree(p, ignore_errors=True)
                    cleaned += 1
        for p in ROOT_DIR.glob("*.egg-info"):
            shutil.rmtree(p, ignore_errors=True)
            cleaned += 1
        for ext in ["*.pyc", "*.pyo", ".coverage*", ".DS_Store", "Thumbs.db"]:
            for p in ROOT_DIR.rglob(ext):
                if ".git" not in p.parts and ".venv" not in p.parts:
                    p.unlink(missing_ok=True)
                    cleaned += 1
        for p in ROOT_DIR.glob("*.db"):
            if "examples" not in str(p):
                p.unlink(missing_ok=True)
                cleaned += 1
        print(f"✔ [VIBE CLEAN] Hoàn tất dọn dẹp ({cleaned} mục đã được làm sạch)!")
        return 0

    else:
        print(f"❌ Không nhận diện được lệnh: '{command}'")
        print("   Gõ 'vibe' hoặc 'vibe help' để xem danh sách các lệnh hỗ trợ.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
