# Scripts Directory (`scripts/`)

Bộ công cụ tất định (Deterministic Guardrails & Lifecycle Tooling) phục vụ **Antigravity 2.0 Remote Agents**:

| Script | Mục đích |
| :--- | :--- |
| `doctor.py` | Kiểm tra sức khỏe môi trường (`.venv`, `node_modules`, `.env`, Docker), Gate 3 readiness & chẩn đoán mạng (`--network`) |
| `smoke_test.py` | Bộ kiểm thử 8 tầng (5 nhóm QA logic) tự động (`--offline` cho sandbox, `--strict` bắt buộc cho Gate 3) |
| `verify_ownership.py` | Cưỡng chế phân vùng mã nguồn (`src/db/`, `src/backend/`, `src/frontend/`, `src/mobile/`) & quét secret |
| `verify_contracts.py` | Kiểm định AST đồng bộ `snake_case` & kiểu dữ liệu giữa DB ↔ Pydantic ↔ TypeScript |
| `verify_migrations.py` | Kiểm tra đồ thị Alembic migration DAG và schema drift |
| `verify_network.py` | Kiểm tra thông mạng đa cổng (Web, Backend API, Database) — Tích hợp cùng `doctor.py --network` |
| `parse_traceback.py` | Cắt tỉa log lỗi còn 15–25 dòng kèm micro-patch prompt cho Self-Healing Loop |
| `register_agents.py` | Xác thực YAML specs 21 Subagents & hiển thị Đội ngũ Tinh gọn Lean Matrix (`--lean`) |
| `checkpoint.py` | Quản lý SDLC checkpoints, Session Resume, Rollback & Snapshot mã nguồn (`checkpoint.py snapshot`) |
| `sync_state.py` | Đồng bộ trạng thái mã nguồn thực tế vào checkpoint |
| `generate_gate_review.py` | Sinh biên bản nghiệm thu Quality Gate 1 / 2 / 3 |
| `bundle_release.py` | Đóng gói bản phát hành `.zip` kèm SHA256 `RELEASE_MANIFEST.json` |
| `snapshot.py` | Chụp và khôi phục snapshot mã nguồn nhanh (hợp nhất với `checkpoint.py`) |
| `setup_frontend.py` | Chuyển đổi Web preset (Next.js / Vite) hoặc thêm Mobile (Expo) |
| `clean_skeleton.py` | Reset hoặc khôi phục bộ khung skeleton & đồng bộ Alembic DB baseline (`--skip-db-sync`) |
| `fix_venv.py` | Sửa shebang `.venv` khi di chuyển thư mục |
| `start_dev.py` | Khởi chạy đồng thời Backend FastAPI và Frontend (live hoặc mock mode) |
| `generate_offline_migration.py` | Sinh migration Alembic offline khi không kết nối PostgreSQL |
| `generate_openapi.py` | Xuất đặc tả `openapi.json` / `openapi.yaml` từ FastAPI app |
| `generate_mocks.py` | Tự động sinh TypeScript Mock Fixtures từ OpenAPI spec & Standalone Mock Server |
| `extract_ts_types.cjs` | Trích xuất AST TypeScript interfaces phục vụ đối chiếu hợp đồng dữ liệu đa tầng |
| `hook_runner.cjs` | Launcher đa nền tảng (Win/Mac/Linux) định tuyến `.venv` / `python3` / `python` cho `.agent/hooks.json` |
| `hook_dispatcher.py` | Bộ điều phối hook kiểm tra quyền sở hữu và quét secret (<15ms) |
| `verify_typescript_offline.py` | Kiểm tra tĩnh cú pháp TypeScript Air-Gapped khi chưa cài `node_modules` |
| `telemetry.py` | Báo cáo chi phí token, mức tiết kiệm theo Model Tiers & thống kê vận hành |
