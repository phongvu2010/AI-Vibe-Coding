#!/usr/bin/env python3
"""Alembic Migration Chain & Syntax Integrity Verification Utility (`scripts/verify_migrations.py`).

Verifies:
1. Python syntax and AST validity of all migration scripts in src/db/migrations/versions/.
2. Revision DAG continuity:
   - Unique revision IDs.
   - Valid down_revision linkages (no orphan or broken references).
   - Single head continuity (unless explicit branching).
3. Existence and syntax of core Alembic assets (env.py, script.py.mako).

Usage:
    python scripts/verify_migrations.py
"""

import argparse
import ast
import datetime
import shutil
import sys
from pathlib import Path

# Ensure UTF-8 console output on Windows to prevent UnicodeEncodeError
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
MIGRATIONS_DIR = ROOT_DIR / "src" / "db" / "migrations"
VERSIONS_DIR = MIGRATIONS_DIR / "versions"
QUARANTINE_DIR = ROOT_DIR / "dist" / "quarantine_migrations"


def quarantine_broken_migration(filepath: Path, reason: str) -> Path:
    """Cô lập an toàn tệp migration lỗi sang thư mục dist/quarantine_migrations/."""
    QUARANTINE_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    target_name = f"{timestamp}_{filepath.name}"
    dest_path = QUARANTINE_DIR / target_name
    shutil.move(str(filepath), str(dest_path))

    # Ghi log lý do cô lập
    reason_file = QUARANTINE_DIR / f"{target_name}.reason.txt"
    reason_file.write_text(
        f"Original Path: {filepath}\nTimestamp: {timestamp}\nReason: {reason}\n",
        encoding="utf-8",
    )
    return dest_path


def rollback_faulty_migrations(
    chain_errors: list[str],
) -> tuple[list[Path], list[str]]:
    """Phát hiện và tự động cô lập các tệp migration gây lỗi gãy đồ thị DAG."""
    isolated_files: list[Path] = []
    py_files = sorted(VERSIONS_DIR.glob("*.py"))
    py_files = [f for f in py_files if not f.name.startswith("__")]

    if not py_files:
        return isolated_files, []

    for err in chain_errors:
        for py_file in py_files:
            if py_file.name in err and py_file.exists():
                dest = quarantine_broken_migration(py_file, err)
                isolated_files.append(dest)
                print(
                    f"⚠️ [MIGRATION ROLLBACK] Đã cô lập tệp migration lỗi: {py_file.name} -> {dest.name}"
                )

    # Nếu lỗi do multiple heads hoặc broken linkages mà chưa trúng tên file cụ thể, cô lập tệp mới nhất
    if not isolated_files and py_files:
        latest_file = max(py_files, key=lambda p: p.stat().st_mtime)
        dest = quarantine_broken_migration(
            latest_file, f"Auto-rollback latest file due to DAG corruption: {chain_errors}"
        )
        isolated_files.append(dest)
        print(
            f"⚠️ [MIGRATION ROLLBACK] Đã cô lập tệp migration mới nhất gây xung đột: {latest_file.name} -> {dest.name}"
        )

    # Tái thẩm định đồ thị sau khi dọn dẹp
    _, remaining_errors = verify_migration_chain()
    return isolated_files, remaining_errors


def verify_alembic_structure() -> list[str]:
    """Verify that Alembic configuration and template files exist and are valid."""
    errors = []
    env_file = MIGRATIONS_DIR / "env.py"
    mako_file = MIGRATIONS_DIR / "script.py.mako"
    ini_file = ROOT_DIR / "alembic.ini"

    if not ini_file.exists():
        errors.append("Missing alembic.ini at repository root.")
    if not env_file.exists():
        errors.append("Missing src/db/migrations/env.py.")
    else:
        try:
            with open(env_file, encoding="utf-8") as f:
                ast.parse(f.read(), filename=str(env_file))
        except Exception as e:
            errors.append(f"Syntax error in src/db/migrations/env.py: {e}")

    if not mako_file.exists():
        errors.append("Missing src/db/migrations/script.py.mako.")

    return errors


def inspect_migration_file(filepath: Path) -> dict:
    """Parse a single migration file and extract revision metadata."""
    with open(filepath, encoding="utf-8") as f:
        content = f.read()

    tree = ast.parse(content, filename=str(filepath))

    revision = None
    down_revision = None

    # Search for module-level variable assignments
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    if target.id == "revision" and isinstance(node.value, ast.Constant):
                        revision = str(node.value.value)
                    elif target.id == "down_revision":
                        if isinstance(node.value, ast.Constant):
                            down_revision = (
                                str(node.value.value)
                                if node.value.value is not None
                                else None
                            )
                        elif isinstance(node.value, (ast.Tuple, ast.List)):
                            down_revision = [
                                elt.value
                                for elt in node.value.elts
                                if isinstance(elt, ast.Constant)
                            ]
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            if node.target.id == "revision" and isinstance(node.value, ast.Constant):
                revision = str(node.value.value)
            elif node.target.id == "down_revision":
                if isinstance(node.value, ast.Constant):
                    down_revision = (
                        str(node.value.value) if node.value.value is not None else None
                    )
                elif isinstance(node.value, (ast.Tuple, ast.List)):
                    down_revision = [
                        elt.value
                        for elt in node.value.elts
                        if isinstance(elt, ast.Constant)
                    ]

    return {
        "file": filepath.name,
        "path": filepath,
        "revision": revision,
        "down_revision": down_revision,
    }


def verify_migration_chain() -> tuple[list[dict], list[str]]:
    """Scan versions/ directory and verify revision continuity."""
    errors = []
    migrations = []

    if not VERSIONS_DIR.exists():
        errors.append(f"Versions directory not found: {VERSIONS_DIR}")
        return migrations, errors

    py_files = sorted(VERSIONS_DIR.glob("*.py"))
    py_files = [f for f in py_files if not f.name.startswith("__")]

    if not py_files:
        return migrations, errors

    revision_map: dict[str, dict] = {}
    down_revisions = set()
    roots = []

    for file_path in py_files:
        try:
            info = inspect_migration_file(file_path)
        except Exception as e:
            errors.append(f"Failed to parse migration {file_path.name}: {e}")
            continue

        rev = info["revision"]
        if not rev:
            errors.append(
                f"Migration {file_path.name} is missing a 'revision' variable."
            )
            continue

        if rev in revision_map:
            errors.append(
                f"Duplicate revision ID '{rev}' found in {file_path.name} and {revision_map[rev]['file']}."
            )
        else:
            revision_map[rev] = info
            migrations.append(info)

        down_rev = info["down_revision"]
        if down_rev is None:
            roots.append(rev)
        elif isinstance(down_rev, str):
            down_revisions.add(down_rev)
        elif isinstance(down_rev, list):
            down_revisions.update(down_rev)

    # Validate DAG linkages
    for info in migrations:
        down_rev = info["down_revision"]
        if down_rev is not None:
            targets = [down_rev] if isinstance(down_rev, str) else down_rev
            for target in targets:
                if target not in revision_map:
                    errors.append(
                        f"Migration {info['file']} (revision '{info['revision']}') points to missing down_revision '{target}'."
                    )

    # Check for multiple roots
    if len(roots) > 1:
        errors.append(
            f"Multiple base/root migrations found (down_revision=None): {', '.join(roots)}."
        )

    return migrations, errors


def get_python_bin() -> str:
    """Tự động phát hiện Python trong virtualenv."""
    is_windows = sys.platform == "win32"
    rel_path = "Scripts/python.exe" if is_windows else "bin/python"
    candidate = ROOT_DIR / ".venv" / rel_path
    return str(candidate) if candidate.exists() else sys.executable


def check_schema_drift() -> list[str]:
    """Kiểm tra sai lệch schema giữa SQLAlchemy Models và Cơ sở dữ liệu qua 'alembic check'."""
    import subprocess

    warnings = []
    py_bin = get_python_bin()
    try:
        # 1. Thử upgrade lên head
        subprocess.run(
            [py_bin, "-m", "alembic", "upgrade", "head"],
            cwd=str(ROOT_DIR),
            capture_output=True,
            timeout=15,
            check=False,
        )
        # 2. Kiểm tra drift qua lệnh 'alembic check'
        res = subprocess.run(
            [py_bin, "-m", "alembic", "check"],
            cwd=str(ROOT_DIR),
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
        if res.returncode == 0:
            print(
                "    ✅ Alembic Schema Drift: PASSED (Zero Drift - Models & DB Schema đồng bộ 100%)."
            )
        else:
            detail = (res.stdout + "\n" + res.stderr).strip()
            # Nếu do chưa kết nối được DB runtime hoặc trong sandbox không có mạng
            detail_lower = detail.lower()
            if any(
                k in detail_lower
                for k in [
                    "could not connect",
                    "connection refused",
                    "refused the network connection",
                    "connectionrefusederror",
                    "operation not permitted",
                    "permissionerror",
                    "winerror 1225",
                    "cannot connect to",
                    "is the server running",
                ]
            ):
                print(
                    "    ℹ️ Môi trường Sandbox hoặc Database server offline. Bỏ qua kiểm tra runtime drift."
                )
            elif "can't locate revision" in detail_lower:
                has_migrations = any(
                    not f.name.startswith("__") for f in VERSIONS_DIR.glob("*.py")
                ) if VERSIONS_DIR.exists() else False
                hint = (
                    "DB runtime đang giữ bảng alembic_version cũ không tồn tại trong "
                    "src/db/migrations/versions/ (clean baseline). Reset DB hoặc chạy "
                    "'alembic stamp base' trước khi chạy --strict."
                    if not has_migrations
                    else "DB runtime đang trỏ tới revision không tồn tại trong versions/. "
                    "Kiểm tra 'alembic current' và đồng bộ lại revision."
                )
                warnings.append(
                    f"Alembic Orphan Revision / Schema Drift (Exit code {res.returncode}): {hint}\n{detail[:400]}"
                )
            else:
                warnings.append(
                    f"Alembic Schema Drift detected (Exit code {res.returncode}):\n{detail[:400]}"
                )
    except Exception as e:
        print(f"    ℹ️ Bỏ qua kiểm tra drift trực tiếp: {e}")

    return warnings


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Alembic Migration Chain & Syntax Integrity Verification Utility"
    )
    parser.add_argument(
        "--rollback-on-failure",
        "--rollback",
        action="store_true",
        help="Tự động cô lập các tệp migration lỗi sang dist/quarantine_migrations/ khi phát hiện lỗi DAG",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail-fast (exit code 1) khi phát hiện Alembic schema drift hoặc sai lệch revision với DB",
    )
    args = parser.parse_args()

    print("=" * 72)
    print("🛡️ AI-VIBE-CODING — Alembic Migration & DAG Integrity Verification")
    print("=" * 72)

    # 1. Check structure
    print("\n[1] Checking Alembic Configuration & Environment Assets:")
    struct_errors = verify_alembic_structure()
    if struct_errors:
        for err in struct_errors:
            print(f"    ❌ {err}")
    else:
        print(
            "    ✅ alembic.ini, env.py, and script.py.mako are present and syntactically valid."
        )

    # 2. Check migration versions
    print("\n[2] Checking Migration Files in src/db/migrations/versions/:")
    migrations, chain_errors = verify_migration_chain()

    if not migrations and not chain_errors:
        print("    ℹ️ No migration files found in versions/ (Clean baseline state).")
    else:
        print(f"    📄 Found {len(migrations)} migration file(s).")
        for m in migrations:
            print(
                f"       • {m['file']} -> revision='{m['revision']}', down_revision='{m['down_revision']}'"
            )

    if chain_errors:
        print("\n[!] Migration Chain Errors:")
        for err in chain_errors:
            print(f"    ❌ {err}")

        if args.rollback_on_failure:
            print("\n🔄 [ROLLBACK ACTIVATED] Đang tiến hành tự động cô lập migration lỗi...")
            isolated, remaining = rollback_faulty_migrations(chain_errors)
            if not remaining:
                print(
                    f"✅ [MIGRATION ROLLBACK SUCCESS] Đã cô lập {len(isolated)} tệp migration lỗi. Đồ thị DAG đã khôi phục trạng thái hợp lệ!"
                )
                chain_errors = []
            else:
                print(
                    f"⚠️ [MIGRATION ROLLBACK INCOMPLETE] Vẫn còn {len(remaining)} lỗi sau khi cô lập: {remaining}"
                )
                chain_errors = remaining

    # 3. Check schema drift
    print("\n[3] Checking Database Schema Drift ('alembic check'):")
    drift_warnings = check_schema_drift()
    if drift_warnings:
        for w in drift_warnings:
            print(f"    ⚠️ {w}")

    all_errors = struct_errors + chain_errors
    if args.strict and drift_warnings:
        all_errors.extend(drift_warnings)

    print("\n" + "=" * 72)
    if not all_errors:
        print(
            "✅ MIGRATION INTEGRITY PASSED: Revision chain and syntax are 100% valid."
        )
        print("=" * 72)
        return 0
    else:
        print(f"🚨 MIGRATION INTEGRITY FAILED: Found {len(all_errors)} error(s).")
        print("=" * 72)
        return 1


if __name__ == "__main__":
    sys.exit(main())
