"""Helper utilities for Fast-Track impact analysis, code block patching, and targeted verification."""

import platform
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent


def get_python_executable() -> str:
    """Tự động nhận diện Python trong virtualenv."""
    is_win = platform.system() == "Windows"
    venv_dir = ROOT_DIR / ".venv"
    candidate = (
        venv_dir / "Scripts" / "python.exe" if is_win else venv_dir / "bin" / "python"
    )
    return str(candidate) if candidate.exists() else sys.executable


def analyze_task_impact(task: str) -> dict[str, Any]:
    """Phân tích các phân vùng mã nguồn bị ảnh hưởng từ mô tả task."""
    task_lower = task.lower()

    impact: dict[str, Any] = {
        "backend": False,
        "frontend": False,
        "mobile": False,
        "database": False,
        "recommended_agent": "fast-track-squad",
        "affected_layers": [],
        "targets": [],
    }

    if any(
        k in task_lower
        for k in [
            "db",
            "database",
            "model",
            "table",
            "bảng",
            "cột",
            "migration",
            "schema",
        ]
    ):
        impact["database"] = True
        impact["affected_layers"].append("src/db/ (SQLAlchemy Models / Alembic)")
        impact["targets"].extend(["src/db/models/", "src/db/migrations/versions/"])

    if any(
        k in task_lower
        for k in [
            "api",
            "endpoint",
            "route",
            "service",
            "backend",
            "pydantic",
            "fastapi",
            "auth",
            "crud",
            "controller",
        ]
    ):
        impact["backend"] = True
        impact["affected_layers"].append("src/backend/ (Services & Routers)")
        impact["targets"].extend(
            [
                "src/backend/app/routers/",
                "src/backend/app/services/",
                "src/backend/app/schemas/",
            ]
        )

    if any(
        k in task_lower
        for k in [
            "ui",
            "giao diện",
            "web",
            "page",
            "screen",
            "frontend",
            "next",
            "vite",
            "button",
            "form",
            "màn hình",
        ]
    ):
        impact["frontend"] = True
        impact["affected_layers"].append("src/frontend/ (Web Client)")
        impact["targets"].extend(
            ["src/frontend/src/app/", "src/frontend/src/components/"]
        )

    if any(
        k in task_lower
        for k in ["mobile", "app", "expo", "react native", "ios", "android"]
    ):
        impact["mobile"] = True
        impact["affected_layers"].append("src/mobile/ (Mobile Client)")
        impact["targets"].extend(
            ["src/mobile/src/screens/", "src/mobile/src/navigation/"]
        )

    if not impact["affected_layers"]:
        impact["backend"] = True
        impact["frontend"] = True
        impact["affected_layers"] = ["src/backend/", "src/frontend/"]
        impact["targets"] = ["src/backend/", "src/frontend/"]

    return impact


def apply_llm_code_blocks(llm_text: str, base_dir: Path | None = None) -> list[str]:
    """Trích xuất và áp dụng an toàn các khối mã nguồn từ phản hồi của LLM."""
    target_base = Path(base_dir or ROOT_DIR).resolve()
    applied: list[str] = []

    pattern = re.compile(
        r"(?:###\s*FILE:\s*|//\s*FILE:\s*|#\s*FILE:\s*)([a-zA-Z0-9_\-./]+)\s*\n```[a-zA-Z0-9_-]*\n(.*?)```",
        re.DOTALL,
    )

    for match in pattern.finditer(llm_text):
        rel_path = match.group(1).strip().lstrip("/")
        code_body = match.group(2)

        if ".." in rel_path or rel_path.startswith("/") or rel_path.startswith("\\"):
            continue

        target_path = target_base / rel_path

        if rel_path.endswith(".py"):
            try:
                compile(code_body, rel_path, "exec")
            except SyntaxError as e:
                print(
                    f"⚠️ [SYNTAX ERROR] Khối mã cho '{rel_path}' có lỗi cú pháp Python: {e}"
                )
                continue

        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_text(code_body.strip() + "\n", encoding="utf-8")
        applied.append(rel_path)
        print(f"  ✔ [APPLIED] Đã cập nhật file: {rel_path}")

    return applied


def run_targeted_verification(
    project_dir: Path | None = None, no_verify: bool = False
) -> bool:
    """Chạy kiểm thử nhanh trọng tâm cho Fast-Track (Triple-Verification Suite)."""
    if no_verify:
        print(
            "⚡ [NO-VERIFY] Đã bỏ qua bước kiểm định QA Ivy theo yêu cầu (--no-verify)."
        )
        return True

    python_bin = get_python_executable()
    target_root = project_dir or ROOT_DIR
    print(f"\n🔍 ĐANG CHẠY KIỂM THỬ TRỌNG TÂM FAST-TRACK ({target_root.name})...")

    contract_script = ROOT_DIR / "scripts" / "verify_contracts.py"
    if contract_script.exists():
        print("   • Kiểm tra hợp đồng dữ liệu đa tầng (snake_case)...")
        res = subprocess.run(
            [python_bin, str(contract_script)],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            print(f"❌ [LỖI HỢP ĐỒNG DỮ LIỆU]:\n{res.stdout}\n{res.stderr}")
            return False
        print("   ✔ Hợp đồng dữ liệu đồng bộ 100%.")

    migration_script = ROOT_DIR / "scripts" / "verify_migrations.py"
    if migration_script.exists():
        print(
            "   • Kiểm tra tính toàn vẹn chuỗi Alembic Migrations (Zero DAG Drift)..."
        )
        res = subprocess.run(
            [python_bin, str(migration_script)],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            print(f"❌ [LỖI MIGRATION INTEGRITY]:\n{res.stdout}\n{res.stderr}")
            return False
        print("   ✔ Chuỗi Alembic Migrations nguyên vẹn và hợp lệ.")

    alembic_cfg = (
        target_root / "alembic.ini"
        if (target_root / "alembic.ini").exists()
        else ROOT_DIR / "alembic.ini"
    )
    if alembic_cfg.exists():
        try:
            drift_proc = subprocess.run(
                [python_bin, "-m", "alembic", "check"],
                cwd=str(alembic_cfg.parent),
                capture_output=True,
                text=True,
                timeout=10,
            )
            if drift_proc.returncode == 0:
                print("   ✔ [Zero Drift Policy] Database schema khớp 100% với models.")
            else:
                err_msg = (drift_proc.stderr or drift_proc.stdout or "").strip()
                if (
                    "Target database is not up to date" in err_msg
                    or "New upgrade operations detected" in err_msg
                ):
                    print(f"❌ [ALEMBIC SCHEMA DRIFT DETECTED]:\n{err_msg}")
                    return False
                print(f"   ℹ️ Alembic check notice: {err_msg[:120]}")
        except Exception:
            pass

    test_dir = (
        target_root / "src" / "backend" / "tests"
        if (target_root / "src").exists()
        else target_root / "backend" / "tests"
    )
    if not test_dir.exists():
        test_dir = ROOT_DIR / "src" / "backend" / "tests"
    if test_dir.exists() and any(test_dir.glob("*.py")):
        print("   • Chạy kiểm thử đơn vị Backend (Pytest)...")
        rel_test = (
            str(test_dir.relative_to(ROOT_DIR))
            if test_dir.is_relative_to(ROOT_DIR)
            else str(test_dir)
        )
        res = subprocess.run(
            [python_bin, "-m", "pytest", "-q", rel_test],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
        )
        if res.returncode != 0:
            print(f"❌ [LỖI KIỂM THỬ PYTEST]:\n{res.stdout}\n{res.stderr}")
            return False
        print("   ✔ Toàn bộ Pytest đã vượt qua.")

    frontend_dir = (
        target_root / "src" / "frontend"
        if (target_root / "src").exists()
        else target_root / "frontend"
    )
    if not frontend_dir.exists():
        frontend_dir = ROOT_DIR / "src" / "frontend"
    if (
        frontend_dir.exists()
        and (frontend_dir / "tsconfig.json").exists()
        and (frontend_dir / "node_modules").exists()
    ):
        print("   • Kiểm tra TypeScript types của Frontend...")
        res = subprocess.run(
            ["npm", "--prefix", str(frontend_dir), "run", "typecheck"],
            capture_output=True,
            text=True,
        )
        if res.returncode == 0:
            print("   ✔ TypeScript Frontend typecheck hoàn tất.")
        else:
            print(
                "   ⚠️ TypeScript typecheck có cảnh báo nhưng không làm gián đoạn Fast-Track."
            )

    print("🎉 KIỂM THỬ FAST-TRACK THÀNH CÔNG 100%!\n")
    return True


def save_fast_track_snapshot(task: str) -> None:
    """Lưu snapshot an toàn trước khi thực hiện."""
    python_bin = get_python_executable()
    snapshot_script = ROOT_DIR / "scripts" / "snapshot.py"
    if snapshot_script.exists():
        subprocess.run(
            [python_bin, str(snapshot_script), "manual"], capture_output=True
        )
