# AI-Vibe-Coding: Tech Lead Orchestration & Agent Guardrails (`AGENTS.md`)

Tài liệu điều phối tối cao cho **Tech Lead (Main Agent)** và hệ sinh thái **21 Subagent Specs (15 Specialist Subagents + 6 Squads)** trên **Antigravity 2.0**. Quy trình chi tiết từng phase nằm trong `.agent/skills/team-pipeline/SKILL.md` (load on-demand).

---

## 1. Chế Độ Vận Hành & Không Gian Thực Thi
1. **Tri-Tier Execution**:
   - **Enterprise (15 Agents / 3 Gates)**: Dự án mới hoặc phân hệ lớn (`discovery` $\to$ `architecture` $\to$ `engineering` $\to$ `qa` $\to$ `release`).
   - **Lean Matrix (7 Agents)**: Tính năng vừa; Tech Lead điều phối trực tiếp `lead-ba`, `tech-planner`, `db-dev`, `frontend-dev`, `backend-dev`, `qa-tester`, `code-reviewer` trên `src/`.
   - **Tactical Fast-Track**: Micro-tasks / bugfix qua `@fast-track-squad`, bỏ qua Gate 1 & 2.
2. **Target Workspace (`src/` In-Place)**:
   - Toàn bộ mã nguồn phát triển trực tiếp trên `src/db/`, `src/backend/`, `src/frontend/`, `src/mobile/`, và hồ sơ kỹ thuật lưu tại `docs/specs/<slug>/`.

---

## 2. RACI Matrix, Model Routing (SSOT) & CLI Guardrails

> **Cross-Platform CLI & Python Resolution**: Ưu tiên Unified CLI `vibe <cmd>` (`./vibe` trên macOS/Linux, `.\vibe.bat` trên Windows, hoặc `python vibe.py <cmd>`). Khi gọi trực tiếp Python, ưu tiên `.venv\Scripts\python.exe` (Windows) / `.venv/bin/python` (macOS/Linux), fallback `python` (tránh gọi cứng `python3` trên Windows).

| Subagent ID | Ownership | Allowed Commands (Whitelist) | Model (`agents_allocation`) |
| :--- | :--- | :--- | :---: |
| **Tech Lead** | Toàn bộ dự án | `invoke_subagent`, `send_message`, `manage_subagents`, root manifests, `git commit` | `inherit` |
| `account-lead` | `docs/specs/<slug>/` | `read_file`, `write_file`, `edit_file` (Cấm shell) | `flash` |
| `uiux-designer` | `docs/specs/<slug>/` | `read_file`, `write_file`, `edit_file`, `python .agent/skills/ui-ux-pro-max/scripts/search.py` (Read-only) | `flash` |
| `lead-ba` (`@ba`) | `docs/specs/<slug>/` | `ask_question`, `read_file`, `write_file`, `edit_file` (Cấm shell) | `pro` |
| `system-architect`, `security-architect`, `tech-planner` (`@planner`) | `docs/specs/<slug>/` | `read_file`, `write_file`, `edit_file` (Cấm shell) | `pro` |
| `db-dev` | `src/db/` | `python -m ruff check src/db/`, `py_compile`, `verify_migrations.py`, `alembic` | `inherit` |
| `frontend-dev` | `src/frontend/`, `src/mobile/` | `npm --prefix src/frontend run typecheck\|lint\|build`, `npm --prefix src/mobile run typecheck` | `flash` |
| `backend-dev` | `src/backend/` | `python -m ruff check src/backend/`, `py_compile` | `inherit` |
| `devops-engineer` | `docker-compose.yml`, `infra/`, `scripts/`, `.dockerignore`, `.env.example` | `docker compose config`, `docker build` | `flash` |
| `qa-tester` | `docs/specs/`, `tests/` | `python scripts/smoke_test.py`, `verify_contracts.py`, `verify_migrations.py`, `pytest`, `typecheck` | `flash` |
| `code-reviewer` | `docs/specs/` | `git status --short`, `git diff --stat`, `git diff -- src/ docs/` (Read-only) | `pro` |
| `release-engineer` | `dist/`, `scripts/` | `python scripts/bundle_release.py`, `git tag` | `flash_lite` |
| `tech-writer` | `docs/specs/`, `docs/company/` | `read_file`, `write_file`, `edit_file` (Cấm shell) | `flash_lite` |
| `handover-lead` | `docs/specs/<slug>/` | `read_file`, `write_file`, `edit_file` (Cấm shell) | `flash` |
| `fast-track-squad` | `src/`, `tests/`, `docs/specs/` | `verify_contracts.py`, `pytest`, `npm run typecheck`, sửa `src/` | `flash` |

### Strict Blacklist (Cấm Tuyệt Đối)
- **Phá hủy dữ liệu/Git**: `rm -rf` ngoài thư mục tạm, `git reset --hard`, `git clean -fdx`, `git checkout .`, `git push --force`, `dropdb`, `DROP DATABASE`.
- **Root Config Protection**: Subagents **cấm sửa** `pyproject.toml`, `alembic.ini`, `requirements.txt`, `src/frontend/package.json`, `src/mobile/package.json`, `docker-compose.yml` (trừ `devops-engineer`). Cần thêm thư viện phải cắm cờ `[DEPENDENCY REQUIRED]` để Tech Lead xử lý.
- **Sandbox Safety**: Cấm `pip install` / `npm install` trần; cấm `next/font/google` hoặc remote fonts gây gọi mạng ngoài khi build; cấm sửa file ngoài thư mục sở hữu (`scripts/verify_ownership.py`).

---

## 3. Cross-Layer Data Contract & Database Standards *(Chi tiết SSOT: [.agent/rules/coding_standards.md](.agent/rules/coding_standards.md))*
- **Uniform `snake_case`**: Tên trường DB Column, Pydantic v2 Schema và TypeScript Interface phải khớp 1:1. Kiểm định tự động qua `python scripts/verify_contracts.py <slug>`.
- **4 Kiểu Chuẩn**: UUID (`Uuid`, `default=uuid.uuid4` $\leftrightarrow$ `UUID` $\leftrightarrow$ `string`), Timestamp (`DateTime(timezone=True)` $\leftrightarrow$ `datetime` UTC $\leftrightarrow$ ISO 8601 `Z`), Array (`JSON`, `default=list` $\leftrightarrow$ `list[T]` $\leftrightarrow$ `T[]`), Enum (`StrEnum` $\leftrightarrow$ TS union type).
- **Supabase Pooler vs DDL**: Runtime dùng `DATABASE_URL` (port `6543`, `ssl=require`, `prepared_statement_cache_size=0`); Alembic DDL migrations bắt buộc dùng `DIRECT_DATABASE_URL` (port `5432`, Session/Direct mode).
- **Cross-DB Isolation**: Tính năng độc quyền PostgreSQL (`pgvector`, `tsvector`, `JSONB`, `RLS`) gắn `@pytest.mark.postgres_only` để SQLite in-memory tự skip an toàn.

---

## 4. Dispatch, Wave Handshake & Self-Healing Protocol
1. **Triệu hồi Subagent, Topology & Registry**:
   - **Flat Matrix (Mặc định cho IDE & Remote Agents)**: Tech Lead gọi trực tiếp từng specialist subagent (`lead-ba`, `tech-planner`, `db-dev`, `frontend-dev`, `backend-dev`, `qa-tester`, `code-reviewer`, `release-engineer`...) hoặc `fast-track-squad` qua `invoke_subagent` để giữ phẳng cây điều phối và kiểm soát tập trung `SQUAD_REGISTRY`.
   - **Hierarchical Squads (Tùy chọn cho Enterprise quy mô lớn)**: Chỉ dùng 5 `*-squad` orchestrators (`discovery-squad`, `architecture-squad`, `dev-squad`, `qa-squad`, `release-squad`) khi cần ủy quyền trọn cụm; mặc định ưu tiên Flat Matrix để tối giản độ trễ và giữ ngữ cảnh phẳng.
   - **Model Routing**: Frontmatter `model:` trong `.agent/agents/*.md` dùng alias native (`pro`, `flash`, `flash_lite`, `inherit`) khớp SSOT `config/model_router.yaml`; `active_generation` chỉ áp dụng cho SDK/Router tooling ngoài.
   - Kiểm tra đồng bộ toàn bộ specs bằng `python scripts/register_agents.py --validate` (hoặc `vibe agents`).
   - Lưu `conversationId` vào `SQUAD_REGISTRY`. Khi sửa lỗi hoặc review fixes, **bắt buộc dùng `send_message(Recipient=conv_id, Message=...)`** để bảo toàn ngữ cảnh.
   - Kết thúc phase/feature gọi `manage_subagents(Action="kill_all")`.
   - **Ownership Attribution**: Hook `post-tool-audit` tự động kiểm tra phân vùng `src/` và secret leak. Tại Wave Handshake Gate, Tech Lead chạy `python scripts/verify_ownership.py --agent <id> --parallel-agents <peer-id>` (hoặc chụp `--snapshot-take pre_wave1` trước khi chạy và kiểm bằng `--snapshot-diff pre_wave1` để attribution chính xác từng file; dùng `Workspace: "share"` nếu cần cách ly tuyệt đối).
2. **Wave 1 $\to$ Handshake $\to$ Wave 2**:
   - Wave 1 chạy song song `db-dev` (`src/db/`) + `frontend-dev` (`src/frontend/` với Mock fixtures) cùng `Workspace: "inherit"`.
   - `db-dev` bàn giao bằng `[HANDSHAKE-HANDOVER]` kèm `Contract Modified: TRUE | FALSE`.
   - Nếu `FALSE`: kích hoạt ngay `backend-dev` (Wave 2). Nếu `TRUE`: nâng version `plan.md`, gửi `[CONTRACT-UPDATE NOTICE]` qua `send_message` tới `frontend-dev` (chờ `[CONTRACT-ALIGNED]` tại Pre-QA Convergence Gate) và chạy ngay `backend-dev`.
3. **Self-Healing Loop (Max 3x)**:
   - Dùng `scripts/parse_traceback.py` cắt log còn 15–25 dòng, gửi `[SELF-HEALING ACTION REQUIRED]` qua `send_message`. Quá 3 vòng kích hoạt Circuit Breaker hỏi User.
4. **Artifact Metadata Header**: Mọi file trong `docs/specs/<slug>/` phải có YAML frontmatter (`feature_slug`, `version`, `artifact_type`, `author`, `created_at`, `updated_at`, `status`, `iteration`).
5. **Checkpoints & Resume**: Sau mỗi Gate chạy `python scripts/checkpoint.py save --phase <phase> --status APPROVED --note "..."` (`vibe resume` / `make resume` khi cần).
6. **Legacy Aliases**: `@ba` $\to$ `lead-ba`, `@planner` $\to$ `tech-planner`, `@*_team` $\to$ `*-squad`, `@ai_team_dev` $\to$ `fast-track-squad`.

---

## 5. Slash Commands (Gợi Ý Cho User Đúng Ngữ Cảnh)
- `/grill-me`: Phỏng vấn làm rõ ý tưởng sơ khai, giả định ngầm, scope trước khi lập PRD.
- `/plan`: Thảo luận kế hoạch từng bước trước khi viết code.
- `/goal`: Tự động triển khai trọn vẹn tính năng từ A $\to$ Z không dừng giữa chừng.
- `/boost`: Bài toán kiến trúc/bảo mật/refactor phức tạp cần suy luận đa chiều.
- `/browser`: Kiểm tra trực quan 5 UI states & responsive (`http://localhost:3000`) sau khi xong Frontend.
- `/schedule`: Đặt cron job chạy `smoke_test.py` hoặc kiểm tra schema drift định kỳ.
- `/learn` / `/compact`: Ghi nhớ quy chuẩn mới vào workspace / nén ngữ cảnh khi hội thoại dài.
