#!/usr/bin/env python3
"""generate_openapi.py — Xuất Bản Đặc Tả OpenAPI Tự Động Từ Ứng Dụng FastAPI (OpenAPI Spec Exporter).

Đảm bảo tài liệu API và các tệp hợp đồng luôn đồng bộ 100% với mã nguồn thật.

Sử dụng:
    python scripts/generate_openapi.py
    python scripts/generate_openapi.py --yaml
    python scripts/generate_openapi.py --out docs/specs/openapi.json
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

try:
    from src.backend.app.main import app
except Exception as e:
    sys.stderr.write(f"❌ Không thể nạp FastAPI app từ src/backend/app/main.py: {e}\n")
    sys.exit(1)


def export_openapi(output_path: Path | None = None, as_yaml: bool = False) -> Path:
    """Trích xuất và xuất bản đặc tả OpenAPI từ FastAPI app."""
    output_dir = ROOT_DIR / "docs" / "specs"
    output_dir.mkdir(parents=True, exist_ok=True)

    if output_path is None:
        output_path = output_dir / ("openapi.yaml" if as_yaml else "openapi.json")

    print("📄 [OPENAPI EXPORTER] Đang trích xuất đặc tả OpenAPI từ FastAPI app...")
    schema = app.openapi()

    if as_yaml or output_path.suffix.lower() in [".yaml", ".yml"]:
        try:
            import yaml

            with open(output_path, "w", encoding="utf-8") as f:
                yaml.dump(schema, f, allow_unicode=True, sort_keys=False)
        except ImportError:
            with open(output_path, "w", encoding="utf-8") as f:
                json.dump(schema, f, indent=2, ensure_ascii=False)
    else:
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(schema, f, indent=2, ensure_ascii=False)

    print(f"✅ [OPENAPI EXPORTER] Đã xuất bản file đặc tả tại: {output_path}")
    return output_path


def main() -> int:
    parser = argparse.ArgumentParser(
        description="AI-Vibe-Coding OpenAPI Spec Exporter"
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=None,
        help="Đường dẫn file đầu ra (mặc định: docs/specs/openapi.json)",
    )
    parser.add_argument(
        "--yaml", action="store_true", help="Xuất bản dưới định dạng YAML"
    )
    args = parser.parse_args()

    export_openapi(output_path=args.out, as_yaml=args.yaml)
    return 0


if __name__ == "__main__":
    sys.exit(main())
