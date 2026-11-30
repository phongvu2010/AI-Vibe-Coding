#!/usr/bin/env python3
"""
verify_typescript_offline.py — Thẩm Định Tĩnh TypeScript Môi Trường Không Mạng (Air-Gapped Static TS Validator).
Thuộc hệ thống AI-Vibe-Coding (Antigravity 2.0).

Chức năng:
1. Thẩm định cú pháp tĩnh và độ toàn vẹn của mã nguồn TypeScript (.ts, .tsx) mà không cần cài đặt node_modules.
2. Kiểm tra quy chuẩn Strict Typing:
   - Zero 'any' (cấm hoàn toàn `: any`, `as any`, `<any>`).
   - Casing chuẩn: Mọi thuộc tính interface/type dữ liệu phải tuân thủ 100% snake_case.
3. Kiểm tra tính toàn vẹn của đường dẫn Import (Relative & Aliased @/):
   - Đảm bảo toàn bộ tệp được import cục bộ thực sự tồn tại trên đĩa cứng.
4. Kiểm tra cân bằng khối lệnh & cặp ngoặc {}, [], () chống lỗi cú pháp cơ bản.
5. Sẵn sàng tích hợp vào Tầng 6 & 7 của smoke_test.py khi chạy chế độ --air-gapped / offline.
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

ROOT_DIR = Path(__file__).resolve().parent.parent

ANY_PATTERN = re.compile(r"(:\s*any\b|as\s+any\b|<any>|Array<any>|Promise<any>)")
CAMEL_CASE_PROP_PATTERN = re.compile(r"^\s*([a-z]+[A-Z0-9][a-zA-Z0-9]*)\s*[?:].*")
SNAKE_CASE_PATTERN = re.compile(r"^[a-z0-9]+(_[a-z0-9]+)*$")
IMPORT_PATTERN = re.compile(r'''(?:import|from)\s+['"]([^'"]+)['"]''')


def check_bracket_balance(code: str, filepath: Path) -> list[str]:
    """Kiểm tra cân bằng ngoặc {}, [], () trong tệp mã nguồn bằng Lexical Scanner."""
    stack: list[tuple[str, int, int]] = []
    template_expr_depth: list[int] = []
    state = "NORMAL"
    i = 0
    n = len(code)
    pairs = {"}": "{", "]": "[", ")": "("}
    line_num = 1

    while i < n:
        ch = code[i]
        nxt = code[i + 1] if i + 1 < n else ""
        if ch == "\n":
            line_num += 1

        if state == "NORMAL":
            if ch == "/" and nxt == "/":
                state = "LINE_COMMENT"
                i += 2
                continue
            elif ch == "/" and nxt == "*":
                state = "BLOCK_COMMENT"
                i += 2
                continue
            elif ch == "'":
                state = "SINGLE_QUOTE"
                i += 1
                continue
            elif ch == '"':
                state = "DOUBLE_QUOTE"
                i += 1
                continue
            elif ch == "`":
                state = "TEMPLATE"
                i += 1
                continue
            elif ch in "{[(":
                stack.append((ch, i, line_num))
            elif ch in "}])":
                if not stack:
                    return [f"Thừa dấu ngoặc đóng '{ch}' tại dòng {line_num}."]
                top, _, _ = stack.pop()
                if top != pairs[ch]:
                    return [
                        f"Ngoặc không khớp: mở '{top}' nhưng đóng '{ch}' tại dòng {line_num}."
                    ]
                if (
                    ch == "}"
                    and template_expr_depth
                    and template_expr_depth[-1] == len(stack)
                ):
                    template_expr_depth.pop()
                    state = "TEMPLATE"
        elif state == "LINE_COMMENT":
            if ch == "\n":
                state = "NORMAL"
        elif state == "BLOCK_COMMENT":
            if ch == "*" and nxt == "/":
                state = "NORMAL"
                i += 2
                continue
        elif state == "SINGLE_QUOTE":
            if ch == "\\":
                i += 2
                continue
            elif ch == "'":
                state = "NORMAL"
        elif state == "DOUBLE_QUOTE":
            if ch == "\\":
                i += 2
                continue
            elif ch == '"':
                state = "NORMAL"
        elif state == "TEMPLATE":
            if ch == "\\":
                i += 2
                continue
            elif ch == "`":
                state = "NORMAL"
            elif ch == "$" and nxt == "{":
                template_expr_depth.append(len(stack))
                stack.append(("{", i, line_num))
                state = "NORMAL"
                i += 2
                continue

        i += 1

    if stack:
        top, _, ln = stack[-1]
        return [f"Chưa đóng dấu ngoặc mở '{top}' bắt đầu tại dòng {ln}."]

    return []


def resolve_import_path(import_str: str, source_file: Path, base_dir: Path) -> bool:
    """Kiểm tra đường dẫn import cục bộ có tồn tại trên đĩa không."""
    # Bỏ qua package bên ngoài
    if not (
        import_str.startswith(".")
        or import_str.startswith("@/")
        or import_str.startswith("~/")
    ):
        return True

    # Xác định thư mục gốc
    if import_str.startswith("@/") or import_str.startswith("~/"):
        sub_path = import_str[2:]
        candidates = [
            base_dir / "src" / sub_path,
            base_dir / sub_path,
        ]
    else:
        target = (source_file.parent / import_str).resolve()
        candidates = [target]

    extensions = [
        "",
        ".ts",
        ".tsx",
        ".js",
        ".jsx",
        ".d.ts",
        "/index.ts",
        "/index.tsx",
        "/index.js",
    ]
    for cand in candidates:
        for ext in extensions:
            test_path = Path(str(cand) + ext)
            if test_path.is_file():
                return True

    return False


def inspect_typescript_file(
    filepath: Path, base_dir: Path, strict: bool = True
) -> dict[str, Any]:
    """Phân tích tĩnh toàn diện một tệp TypeScript/TSX."""
    violations: list[dict[str, str]] = []
    try:
        content = filepath.read_text(encoding="utf-8")
    except Exception as e:
        return {
            "file": str(filepath.relative_to(ROOT_DIR)),
            "passed": False,
            "violations": [{"rule": "FILE_READ_ERROR", "reason": str(e), "line": "1"}],
        }

    # 1. Kiểm tra cặp ngoặc
    bracket_errors = check_bracket_balance(content, filepath)
    for b_err in bracket_errors:
        violations.append(
            {
                "rule": "BRACKET_BALANCE_ERROR",
                "reason": b_err,
                "line": "1",
            }
        )

    lines = content.splitlines()
    in_interface_or_type = False

    for line_num, line in enumerate(lines, start=1):
        stripped = line.strip()

        # Bỏ qua comment
        if stripped.startswith("//") or stripped.startswith("/*"):
            continue

        # 2. Strict Rule: Cấm hoàn toàn từ khóa 'any'
        any_match = ANY_PATTERN.search(line)
        if any_match:
            violations.append(
                {
                    "rule": "STRICT_NO_ANY",
                    "reason": f"Phát hiện kiểu 'any' cấm sử dụng: '{any_match.group(1)}'. Hãy khai báo interface hoặc generic type.",
                    "line": str(line_num),
                }
            )

        # 3. Quản lý khối interface / type data
        if re.match(r"^\s*(export\s+)?(interface|type)\s+[A-Z]", line):
            in_interface_or_type = True
        elif in_interface_or_type and stripped.endswith("}"):
            in_interface_or_type = False

        # 4. Kiểm tra camelCase trong Data Interfaces (chỉ áp dụng cho file types/)
        if (
            in_interface_or_type
            and "types/" in str(filepath).replace("\\", "/")
            and strict
        ):
            camel_match = CAMEL_CASE_PROP_PATTERN.match(line)
            if camel_match:
                prop_name = camel_match.group(1)
                # Bỏ qua một số thuộc tính đặc biệt của React props
                if prop_name not in {
                    "children",
                    "className",
                    "onClick",
                    "onChange",
                    "onSubmit",
                }:
                    violations.append(
                        {
                            "rule": "CONTRACT_SNAKE_CASE_REQUIRED",
                            "reason": f"Thuộc tính '{prop_name}' mang định dạng camelCase. Chuẩn hệ thống yêu cầu 100% snake_case.",
                            "line": str(line_num),
                        }
                    )

        # 5. Kiểm tra tính hợp lệ của đường dẫn import cục bộ
        imp_matches = IMPORT_PATTERN.findall(line)
        for imp in imp_matches:
            if not resolve_import_path(imp, filepath, base_dir):
                violations.append(
                    {
                        "rule": "BROKEN_IMPORT_PATH",
                        "reason": f"Đường dẫn import cục bộ không tồn tại trên đĩa cứng: '{imp}'.",
                        "line": str(line_num),
                    }
                )

    return {
        "file": str(filepath.relative_to(ROOT_DIR)),
        "passed": len(violations) == 0,
        "violations": violations,
    }


def verify_target_directory(
    target_dir: Path, target_name: str, strict: bool = True
) -> dict[str, Any]:
    """Quét và thẩm định toàn bộ tệp TypeScript trong một thư mục đích (frontend/mobile)."""
    if not target_dir.exists():
        return {
            "target": target_name,
            "checked_files": 0,
            "passed": True,
            "violations": [],
            "note": f"Thư mục {target_name} không tồn tại (Bỏ qua).",
        }

    ts_files = [
        f
        for f in target_dir.rglob("*")
        if f.is_file()
        and f.suffix in {".ts", ".tsx"}
        and "node_modules" not in f.parts
        and ".next" not in f.parts
        and ".expo" not in f.parts
        and "dist" not in f.parts
    ]

    all_violations = []
    for ts_file in ts_files:
        res = inspect_typescript_file(ts_file, base_dir=target_dir, strict=strict)
        if not res["passed"]:
            for v in res["violations"]:
                v["file"] = res["file"]
                all_violations.append(v)

    return {
        "target": target_name,
        "checked_files": len(ts_files),
        "passed": len(all_violations) == 0,
        "violations": all_violations,
    }


def run_air_gapped_check(strict: bool = True) -> tuple[bool, dict[str, Any]]:
    """Chạy toàn diện bộ kiểm định Air-Gapped TypeScript cho cả Web và Mobile."""
    frontend_dir = ROOT_DIR / "src" / "frontend"
    mobile_dir = ROOT_DIR / "src" / "mobile"

    web_res = verify_target_directory(frontend_dir, "Web (src/frontend/)", strict)
    mob_res = verify_target_directory(mobile_dir, "Mobile (src/mobile/)", strict)

    overall_passed = web_res["passed"] and mob_res["passed"]
    total_files = web_res["checked_files"] + mob_res["checked_files"]
    total_violations = web_res["violations"] + mob_res["violations"]

    summary = {
        "passed": overall_passed,
        "total_files": total_files,
        "web": web_res,
        "mobile": mob_res,
        "total_violations": total_violations,
    }
    return overall_passed, summary


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Air-Gapped TypeScript Syntax & Strictness Validator"
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        default=True,
        help="Bật chế độ kiểm tra nghiêm ngặt (Zero any, snake_case)",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Xuất kết quả định dạng JSON",
    )
    args = parser.parse_args()

    passed, summary = run_air_gapped_check(strict=args.strict)

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0 if passed else 1

    print("=" * 72)
    print("🛡️ AI-VIBE-CODING — AIR-GAPPED TYPESCRIPT STATIC VALIDATOR")
    print("=" * 72)
    print(f"   • Tổng số tệp TypeScript quét: {summary['total_files']} tệp")
    print(f"   • Web Client (src/frontend/) : {summary['web']['checked_files']} tệp")
    print(f"   • Mobile Client (src/mobile/): {summary['mobile']['checked_files']} tệp")
    print("-" * 72)

    if passed:
        print(
            "✅ [AIR-GAPPED TS PASSED] 100% tệp TypeScript đạt chuẩn Cú pháp, Zero 'any', Imports hợp lệ!"
        )
        print("=" * 72)
        return 0
    else:
        print(
            f"❌ [AIR-GAPPED TS FAILED] Phát hiện {len(summary['total_violations'])} lỗi vi phạm:"
        )
        for v in summary["total_violations"]:
            print(f"   • [{v['rule']}] {v.get('file', '')}:{v.get('line', '1')}")
            print(f"     👉 {v['reason']}")
        print("=" * 72)
        return 1


if __name__ == "__main__":
    sys.exit(main())
