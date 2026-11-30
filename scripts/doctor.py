#!/usr/bin/env python3
"""
doctor.py — Day-0 Environment & Gate 3 Readiness Diagnostic Tool.
Thuộc hệ thống AI-Vibe-Coding (Antigravity 2.0).

Kiểm tra nhanh tình trạng môi trường trước khi vận hành hoặc chạy Gate 3 (`--strict`):
- Python runtime (>= 3.11) & `.venv`
- Các thư viện Python cốt lõi (pytest, ruff, yaml, pydantic, sqlalchemy, alembic, fastapi)
- Node.js / npm & `node_modules` (Web Frontend & Mobile)
- Tệp cấu hình `.env` / `.env.example`
- Docker & Docker Compose
"""

import argparse
import importlib.util
import json
import os
import platform
import shutil
import sys
from pathlib import Path
from typing import Any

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

CORE_PY_MODULES = [
    ("pytest", "pytest"),
    ("ruff", "ruff"),
    ("pyyaml", "yaml"),
    ("pydantic", "pydantic"),
    ("sqlalchemy", "sqlalchemy"),
    ("alembic", "alembic"),
    ("fastapi", "fastapi"),
]


def run_diagnostics(root_dir: Path = ROOT_DIR) -> dict[str, Any]:
    """Run non-destructive environment diagnostics for Offline & Gate 3 Strict readiness."""
    checks: list[dict[str, Any]] = []

    # 1. Python & .venv
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    py_ok = sys.version_info >= (3, 11)
    venv_bin = (
        root_dir / ".venv" / "Scripts" / "python.exe"
        if platform.system() == "Windows"
        else root_dir / ".venv" / "bin" / "python"
    )
    has_venv = venv_bin.exists()
    checks.append(
        {
            "id": "python_runtime",
            "label": "Python Runtime (>= 3.11)",
            "ok": py_ok,
            "strict_required": True,
            "detail": f"Python {py_ver} ({sys.executable})",
            "hint": "" if py_ok else "Cài đặt Python >= 3.11.",
        }
    )
    checks.append(
        {
            "id": "python_venv",
            "label": "Virtualenv (.venv)",
            "ok": has_venv,
            "strict_required": False,
            "detail": str(venv_bin) if has_venv else "Đang dùng Python hệ thống",
            "hint": "" if has_venv else "Chạy: make venv && make install",
        }
    )

    # 2. Core Python packages
    if has_venv:
        venv_lib = root_dir / ".venv" / ("Lib" if platform.system() == "Windows" else "lib")
        if venv_lib.exists():
            for sp in venv_lib.glob("**/site-packages"):
                if str(sp) not in sys.path:
                    sys.path.insert(0, str(sp))

    missing_pkgs = [
        pkg_name
        for pkg_name, mod_name in CORE_PY_MODULES
        if importlib.util.find_spec(mod_name) is None
    ]
    checks.append(
        {
            "id": "python_packages",
            "label": "Core Python Dependencies",
            "ok": len(missing_pkgs) == 0,
            "strict_required": True,
            "detail": (
                "Đầy đủ 7 thư viện cốt lõi"
                if not missing_pkgs
                else f"Thiếu: {', '.join(missing_pkgs)}"
            ),
            "hint": "" if not missing_pkgs else "Chạy: pip install -e '.[dev]'",
        }
    )

    # 3. Node.js & npm
    node_path = shutil.which("node")
    npm_path = shutil.which("npm")
    checks.append(
        {
            "id": "node_npm",
            "label": "Node.js & npm",
            "ok": bool(node_path and npm_path),
            "strict_required": True,
            "detail": f"node={node_path or 'missing'}, npm={npm_path or 'missing'}",
            "hint": "" if (node_path and npm_path) else "Cài đặt Node.js >= 18 LTS.",
        }
    )

    # 4. Frontend & Mobile node_modules (Gate 3 --strict)
    fe_pkg = root_dir / "src" / "frontend" / "package.json"
    fe_nm = root_dir / "src" / "frontend" / "node_modules"
    if fe_pkg.exists():
        checks.append(
            {
                "id": "frontend_node_modules",
                "label": "Web Frontend node_modules (Gate 3 --strict)",
                "ok": fe_nm.exists(),
                "strict_required": True,
                "detail": "Đã cài đặt" if fe_nm.exists() else "Chưa có src/frontend/node_modules",
                "hint": "" if fe_nm.exists() else "Chạy: npm --prefix src/frontend install",
            }
        )

    mob_pkg = root_dir / "src" / "mobile" / "package.json"
    mob_nm = root_dir / "src" / "mobile" / "node_modules"
    if mob_pkg.exists():
        checks.append(
            {
                "id": "mobile_node_modules",
                "label": "Mobile Expo node_modules (Gate 3 --strict)",
                "ok": mob_nm.exists(),
                "strict_required": True,
                "detail": "Đã cài đặt" if mob_nm.exists() else "Chưa có src/mobile/node_modules",
                "hint": "" if mob_nm.exists() else "Chạy: npm --prefix src/mobile install",
            }
        )

    # 5. Environment file (.env)
    env_file = root_dir / ".env"
    env_example = root_dir / ".env.example"
    checks.append(
        {
            "id": "env_file",
            "label": "Environment Config (.env)",
            "ok": env_file.exists(),
            "strict_required": False,
            "detail": (
                "Đã có .env"
                if env_file.exists()
                else f"Chưa có .env ({'có .env.example' if env_example.exists() else 'thiếu .env.example'})"
            ),
            "hint": "" if env_file.exists() else "Chạy: cp .env.example .env",
        }
    )

    # 6. Docker
    docker_path = shutil.which("docker")
    checks.append(
        {
            "id": "docker",
            "label": "Docker CLI",
            "ok": bool(docker_path),
            "strict_required": False,
            "detail": docker_path or "Không tìm thấy docker",
            "hint": "" if docker_path else "Cài Docker Desktop nếu chạy Postgres/Fullstack container.",
        }
    )

    offline_ready = all(
        c["ok"] for c in checks if c["id"] in {"python_runtime", "python_packages"}
    )
    strict_ready = all(c["ok"] for c in checks if c["strict_required"])

    return {
        "root": str(root_dir),
        "os": f"{platform.system()} {platform.release()}",
        "offline_ready": offline_ready,
        "strict_gate3_ready": strict_ready,
        "checks": checks,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="AI-Vibe-Coding — Day-0 Environment & Gate 3 Readiness Doctor"
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Trả về exit code 1 nếu chưa đủ điều kiện chạy Gate 3 (`smoke_test.py --strict`)",
    )
    parser.add_argument("--json", action="store_true", help="Xuất kết quả dạng JSON")
    parser.add_argument("--root", default=str(ROOT_DIR), help="Thư mục gốc dự án")
    args = parser.parse_args()

    report = run_diagnostics(Path(args.root).resolve())

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print("=" * 72)
        print("🩺 AI-VIBE-CODING — ENVIRONMENT & GATE 3 READINESS DOCTOR")
        print(f"   Workspace: {report['root']}")
        print(f"   OS       : {report['os']}")
        print("=" * 72)
        for item in report["checks"]:
            icon = "✅" if item["ok"] else ("❌" if item["strict_required"] else "⚠️")
            print(f"{icon} {item['label']:<42} | {item['detail']}")
            if item["hint"]:
                print(f"   👉 {item['hint']}")
        print("-" * 72)
        print(
            f"• Offline / Sandbox Ready : {'✅ YES' if report['offline_ready'] else '❌ NO'}"
        )
        print(
            f"• Gate 3 (--strict) Ready : {'✅ YES' if report['strict_gate3_ready'] else '⚠️ NOT YET (thiếu điều kiện --strict)'}"
        )
        if os.getenv("ANTIGRAVITY_SUBAGENT_ID"):
            print(f"• Subagent Attribution    : {os.getenv('ANTIGRAVITY_SUBAGENT_ID')}")
        print("=" * 72)

    if args.strict and not report["strict_gate3_ready"]:
        sys.exit(1)
    if not report["offline_ready"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
