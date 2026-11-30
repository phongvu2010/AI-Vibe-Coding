#!/usr/bin/env python3
"""
generate_mocks.py — Tự Động Sinh Mock Fixtures & Mock Server từ OpenAPI Đặc Tả
Thuộc hệ thống AI-Vibe-Coding (Antigravity 2.0).

Chức năng:
1. Trích xuất đặc tả OpenAPI từ docs/specs/<slug>/openapi.yaml (hoặc openapi.json, hoặc FastAPI app trực tiếp).
2. Sinh mã TypeScript Mock Fixtures tự động trong src/frontend/src/lib/api/mocks/:
   - Dữ liệu mẫu chuẩn hóa 100% snake_case.
   - Định dạng UUID v4 (RFC 4122) và ISO 8601 Timestamps ('...Z').
   - Envelope chuẩn hóa PaginatedResponse<T> và ApiResponseWrapper<T>.
3. Hỗ trợ chạy máy chủ Mock Server cục bộ (--serve) phục vụ Wave 1 Frontend Development.

Sử dụng:
    python scripts/generate_mocks.py
    python scripts/generate_mocks.py --spec docs/specs/openapi.json
    python scripts/generate_mocks.py --serve --port 8088
"""

import argparse
import json
import sys
import uuid
from datetime import UTC, datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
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
MOCKS_DIR = ROOT_DIR / "src" / "frontend" / "src" / "lib" / "api" / "mocks"


def load_openapi_spec(spec_path: Path | None = None) -> dict[str, Any]:
    """Tải đặc tả OpenAPI từ tệp chỉ định hoặc tự động trích xuất từ FastAPI app."""
    if spec_path and spec_path.exists():
        content = spec_path.read_text(encoding="utf-8")
        if spec_path.suffix.lower() in [".yaml", ".yml"]:
            try:
                import yaml

                return yaml.safe_load(content) or {}
            except ImportError:
                pass
        try:
            return json.loads(content)
        except Exception:
            pass

    # Tìm trong docs/specs/
    specs_dir = ROOT_DIR / "docs" / "specs"
    candidates = list(specs_dir.glob("**/openapi.json")) + list(
        specs_dir.glob("**/openapi.yaml")
    ) + list(specs_dir.glob("**/openapi.yml"))
    if candidates:
        first = candidates[0]
        content = first.read_text(encoding="utf-8")
        if first.suffix.lower() in [".yaml", ".yml"]:
            try:
                import yaml

                return yaml.safe_load(content) or {}
            except ImportError:
                pass
        try:
            return json.loads(content)
        except Exception:
            pass

    # Trích xuất trực tiếp từ FastAPI App
    try:
        if str(ROOT_DIR) not in sys.path:
            sys.path.insert(0, str(ROOT_DIR))
        from src.backend.app.main import app

        return app.openapi()
    except Exception as e:
        print(f"ℹ️ Không thể trích xuất trực tiếp từ FastAPI app: {e}")
        return {}


def generate_sample_value(prop_name: str, prop_spec: dict[str, Any]) -> Any:
    """Sinh giá trị mẫu dựa trên tên thuộc tính và kiểu OpenAPI."""
    prop_type = prop_spec.get("type", "string")
    prop_format = prop_spec.get("format", "")

    if prop_name in ["id", "user_id", "item_id"] or prop_format == "uuid":
        return str(uuid.uuid4())
    if "email" in prop_name:
        return "alex.techlead@vibe.dev"
    if "name" in prop_name:
        return "Alex Tech Lead"
    if "phone" in prop_name:
        return "+84901234567"
    if "created_at" in prop_name or "updated_at" in prop_name or prop_format == "date-time":
        return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")

    if prop_type == "boolean":
        return True
    if prop_type in ["integer", "number"]:
        return 100 if "limit" in prop_name or "count" in prop_name else 1
    if prop_type == "array":
        return ["sample_item_1", "sample_item_2"]
    if prop_type == "object":
        return {"status": "active"}

    return f"sample_{prop_name}"


def generate_entity_mocks(entity_name: str, schema_spec: dict[str, Any]) -> str:
    """Sinh nội dung file TypeScript mock fixture cho một thực thể."""
    properties = schema_spec.get("properties", {})
    if not properties:
        return ""

    sample_1: dict[str, Any] = {}
    sample_2: dict[str, Any] = {}

    for p_name, p_spec in properties.items():
        v1 = generate_sample_value(p_name, p_spec)
        sample_1[p_name] = v1

        if p_name in ["id", "user_id"]:
            sample_2[p_name] = str(uuid.uuid4())
        elif "email" in p_name:
            sample_2[p_name] = "sarah.qa@vibe.dev"
        elif "name" in p_name:
            sample_2[p_name] = "Sarah QA Lead"
        else:
            sample_2[p_name] = v1

    clean_entity = entity_name.replace("Response", "").replace("Schema", "")

    ts_code = f"""import {{ {clean_entity} }} from '../../../types/{clean_entity.lower()}';
import type {{ PaginatedResponse, ApiResponseWrapper }} from '../client';

/**
 * Wave 1 Mock Fixtures tự động sinh từ OpenAPI đặc tả ({entity_name}).
 * Đồng bộ chuẩn hóa 100% snake_case và RFC 4122 UUID.
 */
export const mock{clean_entity}s: {clean_entity}[] = [
  {json.dumps(sample_1, indent=4, ensure_ascii=False)},
  {json.dumps(sample_2, indent=4, ensure_ascii=False)},
];

/**
 * Wave 1 Mock Fixture: Chuẩn HTTP Paginated Response Envelope
 */
export const mockPaginated{clean_entity}s: PaginatedResponse<{clean_entity}> = {{
  items: mock{clean_entity}s,
  total: mock{clean_entity}s.length,
  skip: 0,
  limit: 100,
}};

/**
 * Wave 1 Mock Fixture: Chuẩn HTTP Data Envelope Wrapper
 */
export const mockWrapped{clean_entity}s: ApiResponseWrapper<{clean_entity}[]> = {{
  data: mock{clean_entity}s,
  status: 200,
  message: "{clean_entity}s retrieved successfully",
  success: true,
}};
"""
    return ts_code


def export_all_mocks(spec_path: Path | None = None) -> list[str]:
    """Quét toàn bộ schemas trong OpenAPI và xuất bản các file mock fixtures."""
    openapi = load_openapi_spec(spec_path)
    schemas = openapi.get("components", {}).get("schemas", {})

    if not schemas:
        print("⚠️ Không tìm thấy schemas trong OpenAPI spec.")
        return []

    MOCKS_DIR.mkdir(parents=True, exist_ok=True)
    generated_files: list[str] = []

    for schema_name, schema_spec in schemas.items():
        # Chỉ sinh mock cho các Schema thực thể dữ liệu chính (Response hoặc Entity)
        if any(
            schema_name.endswith(suffix)
            for suffix in ["Response", "Model", "Item", "Detail"]
        ) or schema_name in ["User"]:
            code = generate_entity_mocks(schema_name, schema_spec)
            if code:
                clean_name = schema_name.replace("Response", "").replace(
                    "Schema", ""
                ).lower()
                out_file = MOCKS_DIR / f"{clean_name}_mock.ts"
                out_file.write_text(code, encoding="utf-8")
                generated_files.append(str(out_file))
                print(f"  ✔ Đã sinh Mock Fixture: {out_file.name} (thực thể '{schema_name}')")

    return generated_files


class MockServerHandler(BaseHTTPRequestHandler):
    """Máy chủ HTTP trả dữ liệu giả lập cho Frontend Dev Wave 1."""

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()

        sample_resp = {
            "status": "success",
            "message": "Wave 1 Mock API Server Active",
            "timestamp": datetime.now(UTC).isoformat(),
            "data": [
                {
                    "id": str(uuid.uuid4()),
                    "email": "alex.techlead@vibe.dev",
                    "full_name": "Alex Tech Lead",
                    "is_active": True,
                    "created_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "updated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                }
            ],
        }
        self.wfile.write(json.dumps(sample_resp, ensure_ascii=False).encode("utf-8"))

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "*")
        self.end_headers()

    def log_message(self, _format, *args):
        sys.stderr.write(f"[{datetime.now().strftime('%H:%M:%S')}] [MOCK SERVER] {args[0]} - {args[1]}\n")


def run_mock_server(port: int = 8088):
    """Khởi động máy chủ Mock Server độc lập."""
    server_address = ("127.0.0.1", port)
    httpd = HTTPServer(server_address, MockServerHandler)
    print("=" * 72)
    print("🚀 AI-VIBE-CODING — WAVE 1 MOCK API SERVER")
    print(f"   Listening on: http://127.0.0.1:{port}")
    print("   CORS Enabled: '*' (Hỗ trợ gọi trực tiếp từ Web Next.js / Vite)")
    print("=" * 72)
    print("Nhấn Ctrl+C để dừng máy chủ.\n")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑 Mock server đã dừng.")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="AI-Vibe-Coding OpenAPI Mock Generator & Server"
    )
    parser.add_argument(
        "--spec", type=Path, default=None, help="Đường dẫn file OpenAPI spec"
    )
    parser.add_argument(
        "--serve", action="store_true", help="Khởi chạy máy chủ Mock Server cục bộ"
    )
    parser.add_argument(
        "--port", type=int, default=8088, help="Cổng Mock Server (mặc định: 8088)"
    )
    args = parser.parse_args()

    if args.serve:
        run_mock_server(args.port)
        return 0

    print("=" * 72)
    print("🎨 AI-VIBE-CODING — OPENAPI MOCK FIXTURE GENERATOR")
    print("=" * 72)
    generated = export_all_mocks(args.spec)
    if generated:
        print(f"\n🎉 [HOÀN TẤT] Đã xuất bản thành công {len(generated)} tệp Mock Fixtures!")
        print(f"   Thư mục lưu trữ: {MOCKS_DIR}")
    else:
        print("\nℹ️ Không có schema mới cần sinh mock.")
    print("=" * 72)
    return 0


if __name__ == "__main__":
    sys.exit(main())
