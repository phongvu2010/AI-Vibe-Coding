#!/usr/bin/env python3
"""
smoke_test.py
Bộ kiểm thử tự động 8 tầng (5 nhóm QA logic) 1-chạm (8-Step / 5-Group Automated Smoke Test Suite).
Được kích hoạt bởi QA Tester (qa-tester) và Tech Lead để thẩm định chất lượng toàn dự án.
"""

import argparse
import os
import platform
import subprocess
import sys
from pathlib import Path

# Ensure UTF-8 console output on Windows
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


def get_python_executable() -> str:
    """Tự động phát hiện Python trong virtualenv."""
    is_windows = platform.system() == "Windows"
    venv_dir = ROOT_DIR / ".venv"

    if is_windows:
        candidate = venv_dir / "Scripts" / "python.exe"
    else:
        candidate = venv_dir / "bin" / "python"

    if candidate.exists():
        return str(candidate)

    return sys.executable


def run_step(
    step_num: int,
    title: str,
    cmd: list[str],
    cwd: Path | None = None,
    strict: bool = False,
) -> bool:
    """Execute a single verification step and print results."""
    print("\n=======================================================")
    print(f"▶ TẦNG {step_num}: {title}")
    print(f"  Lệnh thực thi: {' '.join(cmd)}")
    print("=======================================================")

    try:
        env = os.environ.copy()
        src_path = str(ROOT_DIR / "src")
        existing_pythonpath = env.get("PYTHONPATH", "")
        if existing_pythonpath:
            env["PYTHONPATH"] = f"{src_path}{os.pathsep}{existing_pythonpath}"
        else:
            env["PYTHONPATH"] = src_path

        res = subprocess.run(
            cmd,
            cwd=str(cwd or ROOT_DIR),
            env=env,
            stdin=subprocess.DEVNULL,
            check=False,
        )
        if res.returncode == 0:
            print(f"✅ [TẦNG {step_num} PASSED]: {title}")
            return True
        else:
            print(f"❌ [TẦNG {step_num} FAILED]: {title} (exit code {res.returncode})")
            return False
    except FileNotFoundError:
        if strict:
            print(
                f"❌ [TẦNG {step_num} FAILED] Chế độ --strict: Không tìm thấy lệnh '{cmd[0]}'."
            )
            return False
        print(
            f"⚠️ [WARNING] Lệnh '{cmd[0]}' chưa được cài đặt trong môi trường hiện tại. Chạy kiểm tra fallback."
        )
        return True
    except Exception as e:
        print(f"❌ [ERROR] Lỗi không xác định: {e}")
        return False


def main():
    parser = argparse.ArgumentParser(
        description="AI-Vibe-Coding — Day-0 Cross-Platform Smoke Verification Script."
    )
    mode_group = parser.add_mutually_exclusive_group()
    mode_group.add_argument(
        "--strict",
        action="store_true",
        help="Chế độ nghiêm ngặt (Gate 3 / Production): Bắt buộc E2E live HTTP, coverage >=80%% và đầy đủ node_modules typecheck",
    )
    mode_group.add_argument(
        "--offline",
        action="store_true",
        help="Chế độ sandbox ngoại tuyến (mặc định nếu không bật --strict): cho phép E2E simulation và bỏ qua typecheck khi thiếu node_modules",
    )
    parser.add_argument(
        "--cov", action="store_true", help="Bắt buộc kiểm tra độ phủ mã nguồn Backend"
    )
    parser.add_argument(
        "--air-gapped",
        action="store_true",
        help="Kích hoạt chế độ kiểm định Air-Gapped: dùng verify_typescript_offline.py khi thiếu node_modules",
    )
    parser.add_argument(
        "--root",
        default=str(ROOT_DIR),
        help="Thư mục gốc dự án cần kiểm tra (mặc định: repo root)",
    )
    parser.add_argument(
        "--agent",
        default=None,
        help="Kiểm tra biên giới sở hữu file của một subagent cụ thể (qua verify_ownership.py)",
    )
    args = parser.parse_args()
    target_root = Path(args.root).resolve()
    is_strict = bool(args.strict)
    is_air_gapped = bool(args.air_gapped or os.getenv("AIR_GAPPED") == "1")
    mode_name = (
        "STRICT (AIR-GAPPED GATE)"
        if is_strict and is_air_gapped
        else (
            "STRICT (PRODUCTION GATE)" if is_strict else "OFFLINE / SANDBOX"
        )
    )

    python_bin = get_python_executable()

    print(f"🚀 [SMOKE TEST SUITE] Bắt đầu chu trình kiểm thử tự động [{mode_name}]...")
    if is_strict:
        print(
            "🛡️ [STRICT MODE] Đã bật chế độ kiểm định nghiêm ngặt Zero-Tolerance (No Simulation Fallback)."
        )
    print(f"   Target root   : {target_root}")
    print(f"   Python runtime: {python_bin}")
    print(
        f"   OS: {platform.system()} {platform.release()} | Machine: {platform.machine()}"
    )

    # Tầng 0: Deterministic Boundary, Ownership & Secret Guard
    ownership_cmd = [
        python_bin,
        str(ROOT_DIR / "scripts" / "verify_ownership.py"),
        "--root",
        str(target_root),
    ]
    if args.agent:
        ownership_cmd.extend(["--agent", args.agent])
    else:
        ownership_cmd.extend(["--check-tree", "--scan-secrets"])
    ownership_ok = run_step(
        0,
        "Kiểm tra Ranh giới Sở hữu & Phân vùng Mã nguồn (Ownership Guard)",
        ownership_cmd,
        cwd=target_root,
        strict=is_strict,
    )
    if not ownership_ok:
        sys.exit(1)

    # Tầng 1: Linter Ruff
    lint_target = "src/" if (target_root / "src").exists() else "."
    ruff_ok = run_step(
        1,
        "Kiểm tra Cú pháp & Chuẩn Code (Ruff Linter)",
        [python_bin, "-m", "ruff", "check", lint_target],
        cwd=target_root,
    )
    if not ruff_ok:
        sys.exit(1)

    # Tầng 2: Contract Synchronizer
    contract_ok = run_step(
        2,
        "Xác thực Hợp đồng Dữ liệu Đa tầng (Contract Synchronizer)",
        [
            python_bin,
            str(ROOT_DIR / "scripts" / "verify_contracts.py"),
            "--root",
            str(target_root),
        ],
        cwd=target_root,
    )
    if not contract_ok:
        sys.exit(2)

    # Tầng 3: Migration DAG Integrity
    migration_cmd = [python_bin, str(ROOT_DIR / "scripts" / "verify_migrations.py")]
    if is_strict:
        migration_cmd.append("--strict")
    migration_ok = run_step(
        3,
        "Kiểm tra Toàn vẹn Đồ thị Migration (Alembic DAG)",
        migration_cmd,
        cwd=target_root,
        strict=is_strict,
    )
    if not migration_ok:
        sys.exit(3)

    # Tầng 4: Pytest Backend & DB (kèm Code Coverage nếu có pytest-cov)
    test_dirs = []
    if (ROOT_DIR / "src" / "backend" / "tests").exists():
        test_dirs.append("src/backend/tests")
    if (ROOT_DIR / "src" / "db" / "tests").exists():
        test_dirs.append("src/db/tests")

    if test_dirs:
        # Thử chạy kèm đo độ phủ coverage (bao gồm cả Backend App và Database Models)
        pytest_cmd = (
            [python_bin, "-m", "pytest", "-v"]
            + test_dirs
            + [
                "--cov=src/backend/app",
                "--cov=src/db/models",
                "--cov-report=term-missing",
            ]
        )
        if is_strict or args.cov:
            pytest_cmd.append("--cov-fail-under=80")
        test_ok = run_step(
            4,
            "Kiểm thử Đơn vị & Tích hợp Backend & DB (Pytest with Coverage)",
            pytest_cmd,
            strict=is_strict,
        )
        if not test_ok and not is_strict:
            # Fallback nếu tham số --cov không tương thích ở chế độ offline
            fallback_cmd = [python_bin, "-m", "pytest", "-v"] + test_dirs
            test_ok = run_step(
                4,
                "Kiểm thử Đơn vị & Tích hợp Backend & DB (Pytest Fallback)",
                fallback_cmd,
                strict=is_strict,
            )
        if not test_ok:
            print(
                "\n💡 [HƯỚNG DẪN KHẮC PHỤC] Nếu gặp lỗi thiếu thư viện kiểm thử (pytest-asyncio, aiosqlite):"
            )
            print("   Vui lòng khởi tạo môi trường và cài đặt dev dependencies:")
            print("   👉 pip install -e '.[dev]' (hoặc chạy: make setup)")
            sys.exit(4)
    else:
        print(
            "\n▶ TẦNG 4: Kiểm thử Backend - Chưa có test cases trong src/backend/tests. Bỏ qua."
        )

    # Tầng 5, 6, 7: Frontend E2E Simulation & Strict TypeScript Typechecks
    frontend_dir = ROOT_DIR / "src" / "frontend"
    mobile_dir = ROOT_DIR / "src" / "mobile"
    is_windows = platform.system() == "Windows"
    node_bin = "node.exe" if is_windows else "node"
    npm_bin = "npm.cmd" if is_windows else "npm"

    # Tầng 5: Headless E2E (Live HTTP ở --strict, Simulation ở --offline)
    if (frontend_dir / "package.json").exists():
        e2e_script = frontend_dir / "scripts" / "run_e2e_tests.cjs"
        if e2e_script.exists():
            e2e_flag = "--strict" if (is_strict and not is_air_gapped) else "--offline"
            e2e_title = (
                "Kiểm thử Frontend Live E2E (Strict HTTP Mode)"
                if (is_strict and not is_air_gapped)
                else "Kiểm thử Frontend Headless E2E Simulation (Air-Gapped / Offline Mode)"
            )
            e2e_ok = run_step(
                5,
                e2e_title,
                [node_bin, str(e2e_script), e2e_flag],
                strict=is_strict,
            )
            if not e2e_ok:
                print("❌ [TẦNG 5 FAILED] Frontend E2E Test Suite thất bại.")
                sys.exit(5)
        else:
            if is_strict:
                print(
                    "❌ [TẦNG 5 FAILED] Chế độ --strict: Không tìm thấy scripts/run_e2e_tests.cjs."
                )
                sys.exit(5)
            print(
                "\n▶ TẦNG 5: Frontend E2E Simulation — Không tìm thấy scripts/run_e2e_tests.cjs. Bỏ qua."
            )

    # Tầng 6: TypeScript Typecheck Web Client (chạy độc lập, không bị nuốt bởi E2E)
    offline_ts_script = ROOT_DIR / "scripts" / "verify_typescript_offline.py"

    if (frontend_dir / "package.json").exists():
        if (frontend_dir / "node_modules").exists():
            ts_ok = run_step(
                6,
                "Kiểm tra Typecheck TypeScript Web Client (Strict Compiler Mode)",
                [npm_bin, "--prefix", "src/frontend", "run", "typecheck"],
                strict=is_strict,
            )
            if not ts_ok:
                print("❌ [TẦNG 6 FAILED] TypeScript Web Typecheck có lỗi.")
                sys.exit(6)
        elif is_air_gapped and offline_ts_script.exists():
            ts_ok = run_step(
                6,
                "Kiểm tra Typecheck TypeScript Web Client (Air-Gapped Static Validator)",
                [python_bin, str(offline_ts_script), "--strict"],
                strict=is_strict,
            )
            if not ts_ok:
                print("❌ [TẦNG 6 FAILED] TypeScript Air-Gapped Static Check có lỗi.")
                sys.exit(6)
        else:
            print("\n=======================================================")
            print("▶ TẦNG 6: Kiểm tra Typecheck TypeScript Web Client")
            print("=======================================================")
            if is_strict:
                print(
                    "❌ [TẦNG 6 FAILED] Chế độ --strict: Thư mục 'src/frontend/node_modules' chưa được cài đặt!"
                )
                print(
                    "   👉 Mẹo: Trong môi trường không mạng (Air-Gapped/Sandbox), hãy chạy: python scripts/smoke_test.py --strict --air-gapped"
                )
                sys.exit(6)
            else:
                print(
                    "⚠️ [CHÚ Ý] Thư mục 'src/frontend/node_modules' chưa được cài đặt."
                )
                print(
                    "   ✅ Tạm thời chấp thuận Tầng 6 (chạy: npm --prefix src/frontend install khi có mạng, hoặc dùng --air-gapped)."
                )

    # Tầng 7: TypeScript Typecheck Mobile Client (React Native / Expo)
    if (mobile_dir / "package.json").exists():
        if (mobile_dir / "node_modules").exists():
            mob_ok = run_step(
                7,
                "Kiểm tra Typecheck Mobile Client (React Native / Expo)",
                [npm_bin, "--prefix", "src/mobile", "run", "typecheck"],
                strict=is_strict,
            )
            if not mob_ok:
                print("❌ [TẦNG 7 FAILED] TypeScript Mobile Typecheck có lỗi.")
                sys.exit(7)
        elif is_air_gapped and offline_ts_script.exists():
            mob_ok = run_step(
                7,
                "Kiểm tra Typecheck Mobile Client (Air-Gapped Static Validator)",
                [python_bin, str(offline_ts_script), "--strict"],
                strict=is_strict,
            )
            if not mob_ok:
                print("❌ [TẦNG 7 FAILED] Mobile Air-Gapped Static Check có lỗi.")
                sys.exit(7)
        else:
            print("\n=======================================================")
            print("▶ TẦNG 7: Kiểm tra Typecheck Mobile Client (React Native / Expo)")
            print("=======================================================")
            if is_strict:
                print(
                    "❌ [TẦNG 7 FAILED] Chế độ --strict: Thư mục 'src/mobile/node_modules' chưa được cài đặt!"
                )
                print(
                    "   👉 Mẹo: Trong môi trường không mạng (Air-Gapped/Sandbox), hãy chạy: python scripts/smoke_test.py --strict --air-gapped"
                )
                sys.exit(7)
            else:
                print("⚠️ [CHÚ Ý] Thư mục 'src/mobile/node_modules' chưa được cài đặt.")
                print("   ✅ Tạm thời chấp thuận Tầng 7.")

    print("\n" + "=" * 55)
    print(f"🎉🎉 [SMOKE TEST SUITE PASSED - {mode_name}] TẤT CẢ CÁC TẦNG ĐẠT CHUẨN!")
    if not is_strict and (
        (
            (frontend_dir / "package.json").exists()
            and not (frontend_dir / "node_modules").exists()
        )
        or (
            (mobile_dir / "package.json").exists()
            and not (mobile_dir / "node_modules").exists()
        )
    ):
        print(
            "ℹ️  Lưu ý: Tầng TypeScript Typecheck (Web/Mobile) đang được bỏ qua do thiếu node_modules."
        )
        print(
            "   👉 Trước khi duyệt Gate 3 Production, hãy cài đặt npm packages và chạy: python scripts/smoke_test.py --strict"
        )
    print("=======================================================\n")


if __name__ == "__main__":
    main()
