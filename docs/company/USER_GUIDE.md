# Hướng Dẫn Sử Dụng Nhanh (`AI-Vibe-Coding` — Remote Agents Edition)

## 1. Khởi Tạo Môi Trường (Day-0 Setup)

```bash
# 1. Tạo virtualenv & cài đặt Python dependencies
make venv && make install

# 2. Cài đặt Node dependencies (bắt buộc để chạy Gate 3 --strict)
npm --prefix src/frontend install
npm --prefix src/mobile install   # nếu phát triển Mobile

# 3. Tạo file môi trường & kiểm tra sức khỏe hệ thống
cp .env.example .env
make doctor
```

---

## 2. Vận Hành Với Antigravity 2.0 Remote Agents

### Track 1: Tính Năng Mới / Dự Án Mới (Full SDLC — Mặc Định Chế Độ Lean Matrix)
Giao đề bài (hoặc file brief trong `examples/`) cho **Tech Lead (Main Agent)**:
1. **Discovery (Gate 1)**: `lead-ba` phỏng vấn 1–3 câu hỏi P0 và xuất `docs/specs/<slug>/prd.md` + `ui_ux_spec.md`.
2. **Architecture (Gate 2)**: `tech-planner` (hoặc squad) khóa `plan.md`, `erd.mermaid`, `openapi.yaml`.
3. **2-Wave Engineering**: `db-dev` + `frontend-dev` (Wave 1 song song) $\to$ Handshake $\to$ `backend-dev` (Wave 2).
4. **QA & Review (Gate 3)**: `qa-tester` chạy `smoke_test.py --strict` + `code-reviewer` chấm điểm $\ge 85/100$.
5. **Release**: Đóng gói bản phát hành `.zip` + `UAT_CHECKLIST.md` qua `make release SLUG=<slug>`.

### Track 2: Sửa Lỗi / Micro-Task (Fast-Track)
Dùng trực tiếp subagent `@fast-track-squad` cho các bugfix cục bộ hoặc thêm 1 endpoint/screen nhỏ, bỏ qua Gate 1 & 2 nhưng vẫn bắt buộc qua `verify_contracts.py` và `pytest`.

---

## 3. Các Lệnh Kiểm Định & Vận Hành Cốt Lõi

| Lệnh Makefile | Lệnh Vibe CLI | Mục đích |
| :--- | :--- | :--- |
| `make doctor` | `vibe doctor` | Kiểm tra sức khỏe môi trường, runtime và tính sẵn sàng Gate 3 |
| `python scripts/doctor.py --network` | `vibe doctor --network` | Kiểm tra thông mạng đa cổng Backend :8000, Frontend :3000, Database :5432 & CORS |
| `python scripts/register_agents.py --lean` | `vibe agents --lean` | Xem danh sách 7 Core Agents nòng cốt của Lean Matrix |
| `make ci` | `vibe ci` | Chạy toàn bộ pipeline kiểm định (Ruff, YAML, Agents, Ownership, Contracts, Migrations, Pytest $\ge 80\%$) |
| `make smoke` | `vibe test` | Chạy Smoke Test 8 tầng / 5 nhóm QA (Sandbox / Offline mode) |
| `make smoke-strict` | `vibe test --strict` | Chạy Smoke Test Zero-Tolerance cho Gate 3 (yêu cầu `node_modules` & coverage $\ge 80\%$) |
| `make contracts` | `vibe contract` | Kiểm tra đồng bộ `snake_case` & kiểu dữ liệu giữa DB ↔ Pydantic ↔ Web TS ↔ Mobile TS |
| `make mocks` | `vibe mocks` | Tự động sinh TypeScript Mock Fixtures từ OpenAPI spec phục vụ Wave 1 Mock mode |
| `make openapi` | `vibe openapi` | Xuất đặc tả OpenAPI 3.0+ từ FastAPI backend ra `docs/specs/openapi.json` |
| `make snapshot TAG="..."` | `vibe snapshot take` | Chụp snapshot mã nguồn an toàn (< 1s) lưu trữ tại `dist/snapshots/` |
| `make telemetry` | `vibe telemetry` | Báo cáo chi phí token, mức tiết kiệm theo Model Tiers & biểu đồ thanh trực quan |
| `make dev` | `vibe dev` | Khởi chạy đồng thời Backend FastAPI (`:8000`) và Frontend (`:3000`) |
| `make clean` | `vibe clean` | Dọn dẹp triệt để cache, `.pyc`, coverage, `.egg-info` và các tệp tạm |
| `make release SLUG=<slug>` | `vibe release` | Đóng gói bản phát hành kèm SHA256 manifest |

> Mọi lệnh trên có thể gọi qua `.\vibe.bat <command>` hoặc `python vibe.py <command>` (Windows), và `./vibe <command>` hoặc `python3 vibe.py <command>` (macOS/Linux).
