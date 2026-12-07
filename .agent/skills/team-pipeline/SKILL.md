---
name: team-pipeline
description: >-
  Orchestrates the Multi-Agent Matrix Dev Team pipeline (BA [Elicitation & PRD] -> Planner -> [Wave 1: DB Dev + Frontend Dev -> Wave 2: Backend Dev] -> QA Tester -> Code Reviewer) on Antigravity 2.0. Activate this skill when the user wants to build a full-stack feature, run the multi-agent team workflow, or coordinate tasks across DB, Backend, and Frontend teams.
---

# Multi-Agent Matrix Dev Team Pipeline (`team-pipeline`)

Skill này cung cấp quy trình điều phối chuẩn (Runbook), cơ chế phản hồi tự động (**Feedback Loop & Circuit Breaker**), phòng chống lệch chuẩn hợp đồng (**Contract Desync Prevention**), rào chắn an toàn dòng lệnh (**CLI Guardrails**) và bộ mẫu tài liệu bàn giao (**Artifact Handover Schema**) cho mô hình **Ma trận (Matrix Architecture)** trên Antigravity 2.0.

---

## 1. Sơ Đồ Luồng Thực Thi & Tài Liệu Bàn Giao (Artifact Handover Pipeline)

Mọi tính năng đều được định danh bằng `<feature-slug>` (`kebab-case`) và lưu trữ hồ sơ kỹ thuật tại `docs/specs/<feature-slug>/`:

| Giai đoạn | Subagent | Đầu vào (Input) | Đầu ra (Output Artifact & Code) | Handoff Template |
| :--- | :--- | :--- | :--- | :--- |
| **0. BA & Requirements** | `lead-ba` (`@ba`) | Prompt / Yêu cầu ban đầu từ User | `docs/specs/<feature-slug>/prd.md` (FRs, Business Rules, Edge Cases, BACs, Clarification Log) | [prd-template.md](../../../templates/specs/prd-template.md) |
| **1. Planning** | `tech-planner` (`@planner`) | `prd.md` (đã duyệt) + Codebase hiện tại | `docs/specs/<feature-slug>/plan.md` (Metadata + Data Contract Matrix + API Spec + UI Spec + AC Matrix) | [plan-template.md](../../../templates/specs/plan-template.md) |
| **2A. Wave 1 (DB)** | `db-dev` | `plan.md` (Data Contract) | Code trong `src/db/` (SQLAlchemy 2.0 Models, Repositories, Migrations, Seeds) | - |
| **2B. Wave 1 (Frontend)** | `frontend-dev` | `plan.md` (API Contract + UI Spec) | Code trong `src/frontend/` (TypeScript Types, API Client, Mock Fixtures, 5 UI States) | - |
| **2C. Wave 2 (Backend)** | `backend-dev` | `plan.md` (API Contract) + `src/db/` | Code trong `src/backend/` (Pydantic v2 Schemas, Services, Routers kết nối `src/db/`) | - |
| **3. Testing & Feedback** | `qa-tester` | `plan.md` + Code trong `src/` | Linter + Pytest SQLite Memory + Typecheck + `docs/specs/<feature-slug>/test-report.md` (Bug Tickets) | [test-report-template.md](../../../templates/specs/test-report-template.md) |
| **4. Review & Audit** | `code-reviewer` | `plan.md` + `test-report.md` + `git diff` | Audit `git diff` + `docs/specs/<feature-slug>/review-report.md` (Quality Scorecard & Findings) | [review-report-template.md](../../../templates/specs/review-report-template.md) |
| **5. Release & Handover** | `release-squad` (`release-engineer`, `tech-writer`, `handover-lead`) + `tech-lead` | `review-report.md` (`APPROVED`) + Git status | `USER_MANUAL.md`, `DEPLOYMENT.md`, `UAT_CHECKLIST.md`, `RELEASE_MANIFEST.json`, `.zip` bundle, Conventional Git commit & `kill_all` | - |

---

## 2. Rào Chắn An Toàn Dòng Lệnh (CLI Execution Guardrails — SSOT)

> **Single Source of Truth**: Toàn bộ **Command Whitelist theo vai trò** và **Strict Blacklist** (cấm sửa `pyproject.toml`/`package.json`/`alembic.ini`, cấm `pip install`/`npm install` trần, cấm remote fonts, cấm `rm -rf`/`git reset --hard`) được định nghĩa duy nhất tại [AGENTS.md](../../../AGENTS.md) và [.agent/rules/security_guardrails.md](../../rules/security_guardrails.md). Mọi subagent bắt buộc tuân thủ và dùng cờ `[DEPENDENCY REQUIRED]` khi cần thêm thư viện.

---

## 3. Quy Trình Điều Phối Chi Tiết Cho Tech Lead (Main Agent)

### Bước 0: Khởi chạy `lead-ba` (`@ba`) & Bóc tách Tính năng, Thiết lập PRD (Requirements Elicitation, Slicing & PRD Gate)
Gọi `invoke_subagent`:
- `TypeName`: `"lead-ba"`
- `Role`: `"Business Analyst & Requirements Engineer"`
- `Model`: `"pro"` *(Model Pro đảm bảo tư duy phân tích nghiệp vụ sắc bén, phát hiện điểm mù và thiết lập kịch bản phỏng vấn)*
- `Prompt`: Phân tích prompt ban đầu từ User. Áp dụng **Granular Feature Slicing & High-Leverage Interview Protocol**:
  - Nhận diện quy mô: Nếu là Epic / phân hệ phức hợp (> 5 FRs, đa domain), chủ động bóc tách thành chuỗi các Feature Slugs nguyên tử độc lập (e.g. `order-checkout` -> `order-payment`), lập Ma Trận Bóc Tách Epic và chọn lát cắt MVP (P0) cho chu trình hiện tại.
  - Sử dụng `ask_question` tối đa 1 đến 3 câu hỏi cốt lõi nhất (P0) về lát cắt ưu tiên, ranh giới phạm vi, quyền hạn và quy tắc rẽ nhánh; các điểm chi tiết thứ yếu chủ động đề xuất giải pháp tối ưu trong PRD.
  - Xuất bản PRD tại `docs/specs/<feature-slug>/prd.md` theo mẫu `templates/specs/prd-template.md`.
- **Cổng Nghiệm Thu PRD (PRD Sign-off Gate)**:
  - `ba` trình bày tóm tắt cho User và xin phê duyệt (Sign-off) các đề xuất nghiệp vụ và lộ trình bóc tách Epic.
  - Khi User chấp thuận, tài liệu được gắn `status: APPROVED_BY_USER`.
  - Tech Lead kiểm tra xác nhận sự phê duyệt này trước khi chuyển sang Bước 1.

### Bước 1: Khởi chạy `tech-planner` (`@planner`) & Chuyển hóa PRD thành Hợp đồng Kỹ thuật
Gọi `invoke_subagent`:
- `TypeName`: `"tech-planner"`
- `Role`: `"System Architect & Planner"`
- `Model`: `"pro"` *(Model Pro đảm bảo khả năng tổng hợp kiến trúc sâu và ma trận dữ liệu 3 tầng)*
- `Prompt`: Đọc kỹ tài liệu PRD đã được phê duyệt tại `docs/specs/<feature-slug>/prd.md`, đọc mẫu `templates/specs/plan-template.md`, khảo sát hiện trạng `src/` và tạo bản thiết kế đầy đủ tại `docs/specs/<feature-slug>/plan.md`.
- **Yêu cầu bắt buộc**:
  - Ánh xạ trực tiếp từ `BAC-xx` / `FR-xx` trong PRD sang `AC-xx` (Technical Acceptance Criteria) và `TC-xx` (Test Case ID).
  - Thiết lập bảng **Cross-Layer Data Contract Matrix**: Thống nhất 100% tên trường `snake_case` giữa DB Column, Pydantic Schema và TypeScript Interface.
  - Chuẩn hóa kiểu dữ liệu: UUID (Python `uuid.uuid4`), Timestamps (ISO 8601 UTC), Arrays (`JSON` default list).
  - Cung cấp Wave 1 Mock Fixtures cho Frontend.
  - Ma trận truy xuất Acceptance Criteria (`AC-ID` -> `TC-ID`).

### Bước 2: Khởi chạy Đội ngũ Dev theo Quy trình 2-Wave + Wave Handshake Gate
- **Chiến lược Workspace Mode (`Workspace: "inherit"`)**:
  - Khi gọi `invoke_subagent` cho các Dev Squads, bắt buộc đặt `"Workspace": "inherit"`. Vì `db-dev` (`src/db/`), `frontend-dev` (`src/frontend/`) và `backend-dev` (`src/backend/`) thao tác trên các thư mục độc lập tuyệt đối, việc kế thừa workspace loại bỏ xung đột Git và giúp Wave 2 cùng QA nhìn thấy code ngay lập tức mà không cần merge branch.
- **Quản lý Định danh Hội thoại (Squad Conversation Registry)**:
  - Tech Lead **BẮT BUỘC lưu lại Conversation ID** của từng Dev Squad:
    `SQUAD_REGISTRY = {"db-dev": conv_id_db, "frontend-dev": conv_id_fe, "backend-dev": conv_id_be}`
  - Registry này dùng để định tuyến toàn bộ thông điệp sửa lỗi trong vòng đời tính năng qua `send_message`.
- **Wave 1 (Triển khai song song `db-dev` & `frontend-dev`)**:
  - Gọi đồng thời `db-dev` (`Model: "inherit"`) và `frontend-dev` (`Model: "flash"`) bằng 2 lời gọi `invoke_subagent` song song trong cùng một turn.
  - `db-dev` xây dựng models (kế thừa `UUIDPrimaryKeyMixin`, mảng dùng `JSON`), repositories async (dùng `selectinload`), migrations (dùng `DIRECT_DATABASE_URL` port 5432 nếu có Supabase, hoặc `generate_offline_migration.py` nếu không có PostgreSQL) và seeds tại `src/db/`.
  - `frontend-dev` xây dựng TypeScript types, API client wrapper, mock fixtures và UI components xử lý đủ 5 trạng thái (Default, Loading, Empty, Error, Success) tại `src/frontend/` (hỗ trợ `isMockMode()` với cờ `NEXT_PUBLIC_USE_MOCKS=true` để phát triển và kiểm chứng UI độc lập).
- **Wave Handshake Gate, Cảnh Báo Lệch Schema Sớm & Tối Ưu Hóa Tiến Độ Pipelined**:
  - `db-dev` khi xong Wave 1 bắt buộc gửi thông điệp `[HANDSHAKE-HANDOVER]` kèm cờ `Contract Modified: TRUE | FALSE`.
  - Tech Lead kiểm tra chéo (dùng `--snapshot-diff pre_wave1` nếu đã chụp `--snapshot-take pre_wave1` trước Wave 1, hoặc `--parallel-agents frontend-dev` khi chạy song song trên `Workspace: "inherit"`):
    ```bash
    python scripts/verify_ownership.py --agent db-dev --parallel-agents frontend-dev
    python -m py_compile src/db/models/*.py
    python -m ruff check src/db/
    ```
  - Xác nhận models compile sạch sẽ và được export đầy đủ tại `src/db/models/__init__.py`. Nếu có lỗi cú pháp, gửi ngay `[SELF-HEALING ACTION REQUIRED]` qua `send_message` tới `SQUAD_REGISTRY["db-dev"]`.
  - **Cơ chế Cảnh báo Lệch Schema Sớm & Xử Lý Bất Đồng Bộ (Early Drift & Async Ingestion Protocol)**:
    - **Nếu `Contract Modified: FALSE`**: Models khớp 100% với `plan.md`. Tech Lead **KÍCH HOẠT NGAY `backend-dev` (Wave 2)** mà không cần chờ `frontend-dev` xong 100%. Backend chạy gối đầu song song với Frontend (Pipelined Wave Execution) giúp rút ngắn 25-40% tổng thời gian phát triển!
    - **Nếu `Contract Modified: TRUE`**:
      1. Tech Lead cập nhật ngay `docs/specs/<feature-slug>/plan.md`, nâng `version` (`1.0.0` $\to$ `1.1.0`), đồng bộ lại **Cross-Layer Data Contract Matrix** và **API Contract**.
      2. Tech Lead gửi ngay thông điệp `[CONTRACT-UPDATE NOTICE]` qua `send_message` tới `SQUAD_REGISTRY["frontend-dev"]` (bất đồng bộ phi chặn). `frontend-dev` hoàn thành thao tác nguyên tử hiện tại, tiếp nhận thông báo ở turn kế tiếp, cập nhật types/mocks và phản hồi `[CONTRACT-ALIGNED]`.
      3. Tech Lead **KHÔNG CẦN CHỜ** Frontend mà kích hoạt ngay `backend-dev` (Wave 2) bám sát theo `plan.md` v1.1.0 (zero blocking).
      4. **Chốt Hội Tụ Trước QA (Pre-QA Wave Convergence Gate)**: Trước khi chuyển sang Bước 3 (QA Testing), Tech Lead chốt hội tụ: chỉ chuyển `NEXT_PUBLIC_USE_MOCKS=false` và kích hoạt `qa-tester` khi CẢ HAI squad đều hoàn thành (`backend-dev` xong live API và `frontend-dev` đã gửi `[CONTRACT-ALIGNED]`). Triệt tiêu 100% rủi ro lệch hợp đồng.
- **Wave 2 (Triển khai `backend-dev` gối đầu song song & Đồng bộ Live API)**:
  - Gọi `backend-dev` (`Model: "inherit"`) trong `invoke_subagent` và ghi nhận `conv_id_be`.
  - `backend-dev` tạo Pydantic v2 schemas (`ConfigDict(from_attributes=True)`), services nghiệp vụ và API routers tại `src/backend/`, kết nối trực tiếp với models từ `src/db/` qua `PYTHONPATH=src`.
  - **Đồng bộ Mock → Live API & Cache Invalidation**: Khi cả `backend-dev` và `frontend-dev` đều hoàn tất, chuyển `NEXT_PUBLIC_USE_MOCKS=false`. Typed API client tự động áp dụng `cache: 'no-store'`, header `Cache-Control: 'no-cache'`, và gọi `clearClientApiCache()` để xóa sạch cache mock cũ.

### Bước 3: Khởi chạy `qa-tester` & Vòng lặp Tự sửa lỗi (Self-Healing Loop)
Gọi `invoke_subagent` với `TypeName: "qa-tester"`, `Model: "flash"`:
- *(Dùng Model Flash giúp hoàn thành chuỗi CLI linter/tests nhanh hơn 60% và tiết kiệm token)*.
- `qa-tester` chạy **chuỗi kiểm định 8 tầng tự động (`python scripts/smoke_test.py`: Tầng 0 → Tầng 7)** tương ứng với 5 nhóm QA logic (dùng `--strict` trước Gate 3 Production):
  0. **Tầng 0 - Ownership & Secret Guard**: `python scripts/verify_ownership.py --check-tree --scan-secrets`
  1. **Tầng 1 - Linter**: `python -m ruff check src/` (ưu tiên `vibe` / `.venv` python)
  2. **Tầng 2 - Contract Verification**: `python scripts/verify_contracts.py <feature-slug>`
     *(Kiểm tra tự động tính toàn vẹn của Cross-Layer Contract Matrix và chuẩn casing snake_case giữa Pydantic và TypeScript)*.
  3. **Tầng 3 - Migration DAG & Zero Drift**: `python scripts/verify_migrations.py [--strict]` & `alembic check`
  4. **Tầng 4 - Pytest + Coverage ($\ge 80\%$)**: `python -m pytest src/backend/tests src/db/tests -v --cov=src/backend/app` *(tự động nhận `pythonpath = ["src"]` từ `pyproject.toml`; test đặc thù PostgreSQL gắn `@pytest.mark.postgres_only` tự skip an toàn trên SQLite in-memory)*.
  5. **Tầng 5 - Frontend Headless E2E**: `run_e2e_tests.cjs` (`--offline` ở sandbox / `--strict` live HTTP ở Gate 3).
  6. **Tầng 6 & 7 - Client Typecheck (Web & Mobile)**: `npm --prefix src/frontend run typecheck` & `npm --prefix src/mobile run typecheck` *(bắt buộc cài `node_modules` khi chạy `smoke_test.py --strict` tại Gate 3)*.
  7. **Visual UI Verification (Do Tech Lead điều phối)**: Vì `qa-tester` không có tool `invoke_subagent`, **Tech Lead (Main Agent)** trực tiếp gọi `invoke_subagent(TypeName="browser", Model="flash", ...)` (hoặc khuyến nghị User chạy `/browser http://localhost:3000/<route>`) khi nhận `[VISUAL-VERIFICATION-REQUIRED]` từ `qa-tester` để kiểm định trực quan 5 trạng thái giao diện (*Default*, *Loading*, *Empty*, *Error*, *Success*) và responsive desktop/mobile.
  8. **Domain E2E Alignment**: `qa-tester` đối chiếu `TC-xx` trong `docs/specs/<feature-slug>/plan.md` để bổ sung test tích hợp/E2E đúng domain tính năng mới, không chỉ dựa vào kịch bản skeleton mặc định.
- Xuất báo cáo theo mẫu `templates/specs/test-report-template.md` tại `docs/specs/<feature-slug>/test-report.md` (bao gồm Bảng Kiểm Định Trực Quan Mục 2.2).
- **Vòng lặp Self-Healing (Tự sửa lỗi) & Bảo Toàn Ngữ Cảnh (Context Preservation)**:
  - Nếu `overall_status: FAILED`:
    - **Bảo toàn Ngữ cảnh**: Tech Lead **BẮT BUỘC sử dụng `send_message`** gửi yêu cầu sửa lỗi tới Conversation ID của squad liên quan (`SQUAD_REGISTRY[target_agent]`).
    - **TUYỆT ĐỐI KHÔNG** gọi `invoke_subagent` tạo mới agent cho cùng squad trong vòng lặp Self-Healing. Tái sử dụng Conversation ID giúp Subagent duy trì 100% ngữ cảnh (working memory, code context, terminal logs), giảm 70% token tiêu hao và sửa lỗi chính xác gấp 3 lần.
    - *Ngoại lệ*: Chỉ khi `send_message` gặp lỗi (agent đã terminated/crashed) mới gọi `invoke_subagent` khởi tạo agent mới kèm tóm tắt ngữ cảnh.
    - **Quy chuẩn Cắt tỉa Nhật ký Lỗi Chống Phình Ngữ Cảnh (Anti-Bloat Traceback Rule)**:
      Tech Lead TUYỆT ĐỐI KHÔNG copy-paste toàn bộ output log của terminal. Chỉ trích xuất đúng **15-25 dòng trọng tâm nhất** mô tả chính xác điểm gãy (dòng file, loại ngoại lệ, assertion failure).
    - Mẫu thông điệp điều phối:
      ```text
      [SELF-HEALING ACTION REQUIRED]
      - Feature: <feature-slug>
      - Iteration: <iteration_number> / 3
      - Target Agent: db-dev (src/db/) | backend-dev (src/backend/) | frontend-dev (src/frontend/)
      - Target File & Line: <đường_dẫn_file>#L...
      - Failed Test ID: <mã test case hoặc tên hàm test>
      - Diagnostics & Traceback (Pruned 15-25 lines):
        <chỉ dán 15-25 dòng traceback trọng tâm từ Mục 4 test-report.md>
      - Reproduction Command: <lệnh tái hiện lỗi>
      - Instructions: Phân tích nguyên nhân và khắc phục triệt để trong thư mục phân quyền. Chạy smoke test và gửi báo cáo [FIX-COMPLETED] khi hoàn tất.
      ```
    - Dev Squad sửa lỗi và phản hồi lại bằng thông điệp `[FIX-COMPLETED]` (tóm tắt súc tích trong 3-5 gạch đầu dòng):
      ```text
      [FIX-COMPLETED]
      - Feature: <feature-slug>
      - Iteration: <iteration_number>
      - Target Agent: <tên_agent>
      - Modified Files: <danh sách files đã sửa>
      - Contract Modified: TRUE | FALSE
      - Contract Changes: <chi tiết thay đổi schema/endpoint nếu TRUE, hoặc NONE>
      - Resolved Bug IDs: <BUG-01, ...>
      - Summary of Fix: <tóm tắt ngắn gọn giải pháp trong 3-5 gạch đầu dòng>
      ```
    - **Contract Drift Protection**: Nếu `Contract Modified: TRUE`, Tech Lead cập nhật `docs/specs/<feature-slug>/plan.md`, nâng `version` (e.g. `1.1.0`), đồng bộ lại Cross-Layer Data Contract Matrix và gửi thông báo cho squad liên quan qua `send_message`.
    - Tech Lead yêu cầu `qa-tester` chạy lại bài test. Tăng `iteration` thêm 1.
    - **Cơ chế Ngắt Mạch (Circuit Breaker)**: Tối đa **3 lần lặp**. Nếu quá 3 lần vẫn thất bại, tạm dừng và báo cáo sự cố cho User.

### Bước 4: Khởi chạy `code-reviewer` & Vòng lặp Phản hồi Review
Khi `test-report.md` đạt `PASSED 100%`:
- Gọi `invoke_subagent` với `TypeName: "code-reviewer"`, `Model: "pro"`.
- *(Dùng Model Pro để phân tích chuyên sâu các lỗ hổng bảo mật OWASP, N+1 query và Data Contract Alignment)*.
- `code-reviewer` thực thi **Token-Optimized Audit Protocol**:
  1. `git status --short` quét nhanh các file mới và sửa đổi.
  2. `git diff --stat` đo lường quy mô thay đổi.
  3. `git diff -- src/ docs/ ':!*package-lock.json' ':!*.lock' ':!*.min.*'` loại trừ lockfiles/minified files, dồn 100% token budget vào logic nghiệp vụ và 5 tiêu chí Quality Gate.
  4. Chấm điểm Quality Gate Scorecard và xuất `docs/specs/<feature-slug>/review-report.md`.
- **Vòng lặp Phản hồi Review (Review Feedback Loop) & Bảo Toàn Ngữ Cảnh**:
  - Nếu Verdict là `CHANGES_REQUESTED` (có lỗi `[CRITICAL]` hoặc `[MAJOR]`):
    - Tech Lead **BẮT BUỘC sử dụng `send_message`** gửi thông điệp tới `SQUAD_REGISTRY[target_agent]`, KHÔNG gọi mới `invoke_subagent`.
      ```text
      [REVIEW-FIX ACTION REQUIRED]
      - Feature: <feature-slug>
      - Iteration: <iteration_number> / 3
      - Target Agent: db-dev (src/db/) | backend-dev (src/backend/) | frontend-dev (src/frontend/)
      - Finding ID: <REV-01, ...>
      - Severity: [CRITICAL] | [MAJOR]
      - Target File & Line: <đường_dẫn_file>#L...
      - Issue Description & Diff:
        <mô tả và code diff từ Mục 3 review-report.md>
      - Remediation Guidance: <hướng dẫn sửa của reviewer>
      - Instructions: Khắc phục đúng các điểm vi phạm trên trong thư mục phân quyền. Chạy smoke test và gửi báo cáo [FIX-COMPLETED] khi hoàn tất.
      ```
    - Dev Squad sửa lỗi và gửi `[FIX-COMPLETED]`. Nếu `Contract Modified: TRUE`, Tech Lead cập nhật `plan.md`.
    - Tech Lead yêu cầu `qa-tester` chạy lại bài test để chống lỗi hồi quy (regression), sau đó yêu cầu `code-reviewer` thẩm định lại. Tối đa 3 vòng lặp.
  - Khi Verdict đạt `APPROVED`, chuyển sang Bước 5.

### 3.1. Bộ Mẫu Thông Điệp Điều Phối Nội Bộ & Giao Thức Ngắt Mạch (Circuit Breaker Protocol)

Khi trao đổi thông tin giữa Tech Lead Orchestrator và các Subagents, BẮT BUỘC sử dụng các mẫu thông điệp chuẩn hóa sau:

#### Mẫu 1: Chỉ thị sửa lỗi khi QA thất bại (`[SELF-HEALING ACTION REQUIRED]`)
```text
[SELF-HEALING ACTION REQUIRED]
- Feature: <feature-slug>
- Iteration: <iteration_number> / 3
- Target Agent: db-dev (src/db/) | backend-dev (src/backend/) | frontend-dev (src/frontend/)
- Target File & Line: <đường_dẫn_file>#L...
- Failed Test ID: <tên hàm test hoặc mã lỗi>
- Diagnostics & Traceback:
  <dán nội dung traceback cắt tỉa 15-25 dòng>
- Instructions: Phân tích nguyên nhân và khắc phục triệt để trong phạm vi quyền hạn.
```

#### Mẫu 2: Chỉ thị sửa đổi sau Review (`[REVIEW-FIX ACTION REQUIRED]`)
```text
[REVIEW-FIX ACTION REQUIRED]
- Feature: <feature-slug>
- Iteration: <iteration_number> / 3
- Target Agent: db-dev | backend-dev | frontend-dev
- Finding ID: <REV-01, ...>
- Severity: [CRITICAL] | [MAJOR]
- Target File & Line: <đường_dẫn_file>#L...
- Issue Description: <mô tả vi phạm kiến trúc, bảo mật hoặc N+1>
- Remediation Guidance: <hướng dẫn sửa đổi của reviewer>
```

#### Mẫu 3: Phản hồi hoàn tất sửa lỗi từ Dev Squad (`[FIX-COMPLETED]`)
```text
[FIX-COMPLETED]
- Feature: <feature-slug>
- Iteration: <iteration_number>
- Target Agent: <db-dev | backend-dev | frontend-dev>
- Modified Files: <danh sách files đã sửa>
- Contract Modified: TRUE | FALSE
- Resolved Bug/Finding IDs: <BUG-01, REV-01, ...>
- Summary of Fix: <tóm tắt ngắn gọn giải pháp và kết quả smoke test cục bộ>
```

#### Mẫu 4: Báo cáo leo thang ngắt mạch khi quá 3 lần lặp (`[CIRCUIT BREAKER ESCALATION]`)
```text
[CIRCUIT BREAKER ESCALATION]
- Feature: <feature-slug>
- Status: PAUSED_FOR_HUMAN_INTERVENTION
- Iterations Executed: 3 / 3
- Root Cause Summary: <tóm tắt lý do hệ thống không tự khắc phục được sau 3 lần lặp>
- Blocking Issues: <danh sách các bài test hoặc findings còn tắc nghẽn>
- Proposed Solutions: <đề xuất giải pháp cụ thể cho Tech Lead / PO xem xét can thiệp>
```
*Quy tắc ngắt mạch*: Khi kích hoạt Mẫu 4, subagents lập tức dừng vòng lặp tự sửa (ngăn chặn token bleeding), ghi lại log sự cố và chuyển giao quyền xử lý cho con người.

#### Mẫu 5: Thông báo cập nhật hợp đồng (`[CONTRACT-UPDATE NOTICE]`)
```text
[CONTRACT-UPDATE NOTICE]
- Feature: <feature-slug>
- Schema Version: <new_version, ví dụ: 1.1.0>
- Changed Models: <tên model hoặc bảng bị thay đổi>
- Breaking Fields / Diff: <danh sách field thay đổi>
- Instructions: Cập nhật ngay types và mock fixtures theo spec mới. Chạy typecheck và phản hồi [CONTRACT-ALIGNED].
```

### Bước 5: Release, Tài liệu Bàn giao, Đóng gói Git Commit & Dọn Dẹp Subagent
Khi `review-report.md` đạt `APPROVED` (Quality Gate 3 passed):
1. **Kích hoạt `release-squad` (hoặc song song `tech-writer`, `handover-lead`, `release-engineer`)**:
   - `tech-writer` (`Model: "flash_lite"`): Soạn thảo `USER_MANUAL.md`, `API_GUIDE.md`, `DEPLOYMENT.md` tại `docs/specs/<feature-slug>/`.
   - `handover-lead` (`Model: "flash"`): Chuyển hóa Gherkin user stories thành `docs/specs/<feature-slug>/uat_checklist.md` kèm lệnh trải nghiệm 1-chạm (`make dev` / `make docker-up`).
   - `release-engineer` (`Model: "flash_lite"`): Chạy `python scripts/bundle_release.py --feature <feature-slug>` để đóng gói `.zip` và sinh `RELEASE_MANIFEST.json` (SHA256 checksums).
2. **Kiểm tra trạng thái Git & Cập nhật Manifest Gốc**:
   - Nếu trong các phase trước có cờ `[DEPENDENCY REQUIRED]`, Tech Lead Orchestrator trực tiếp kiểm tra và cập nhật `pyproject.toml` hoặc `src/frontend/package.json`.
   - Chạy `git status --short` kiểm tra toàn bộ file mới và thay đổi trong `src/`, `docs/specs/<feature-slug>/`, và các file manifest.
3. **Thực hiện Commit chuẩn hóa**:
   ```bash
   git add src/ docs/specs/<feature-slug>/
   git add pyproject.toml src/frontend/package*.json 2>/dev/null || true
   git commit -m "feat(<feature-slug>): implement <tên tính năng ngắn gọn>

   - DB: add SQLAlchemy 2.0 models & migrations in src/db/
   - Backend: implement FastAPI schemas, services & endpoints in src/backend/
   - Frontend: build Next.js UI components & typed API client in src/frontend/
   - Quality: 100% tests passed, code review approved
   - Specs: docs/specs/<feature-slug>/plan.md"
   ```
3. **Tự Động Hóa Dọn Dẹp Subagent (Subagent Lifecycle Cleanup)**:
   - Sau khi commit hoàn tất, Tech Lead Orchestrator **tự động gọi công cụ `manage_subagents` với `Action: "kill"`** cho toàn bộ Conversation IDs trong `SQUAD_REGISTRY` (hoặc `Action: "kill_all"`).
   - *Mục đích*: Giải phóng tài nguyên hệ thống, bộ nhớ và các background tasks của Antigravity 2.0, bảo đảm không bị rò rỉ context hoặc subagents zombie cho tính năng tiếp theo.
4. Tổng hợp báo cáo nghiệm thu hoàn tất cho User kèm xác nhận dọn dẹp sạch sẽ.

---

## 4. Hướng Dẫn Khuyến Nghị Slash Commands Theo Bối Cảnh Thực Tế

Tech Lead Orchestrator chủ động nhận diện bối cảnh và gợi ý các Slash Commands phù hợp cho người dùng:

- Khi người dùng gửi ý tưởng mới còn mơ hồ $\to$ Khuyến nghị dùng `/grill-me` để kích hoạt phiên phỏng vấn nghiệp vụ chuyên sâu với `ba`.
- Khi người dùng muốn đội dev thực thi tự động xuyên suốt từ A $\to$ Z không dừng $\to$ Khuyến nghị dùng `/goal`.
- Khi người dùng muốn giải quyết bài toán kiến trúc/thuật toán phức tạp $\to$ Khuyến nghị dùng `/boost` (Deep Thinking).
- Khi người dùng muốn khảo sát kế hoạch trước khi code $\to$ Khuyến nghị dùng `/plan`.
- Khi người dùng muốn trực quan hóa cách các subagent phối hợp $\to$ Khuyến nghị dùng `/teamwork-preview`.
- Khi người dùng vừa hướng dẫn một quy tắc tùy chỉnh hoặc sửa lỗi thành công $\to$ Khuyến nghị dùng `/learn`.
- Khi người dùng cần audit trực quan UI/UX Next.js $\to$ Khuyến nghị dùng `/browser`.
- Khi người dùng cần hẹn giờ kiểm thử định kỳ $\to$ Khuyến nghị dùng `/schedule`.

