# AI-Vibe-Coding Playbook: RACI, SLA & 5-Phase Pipeline

Tài liệu vận hành hợp nhất cho **AI-Vibe-Coding Software House** (Antigravity 2.0 Remote Agents). Quy chuẩn điều phối chi tiết xem tại [AGENTS.md](../../AGENTS.md) và [team-pipeline/SKILL.md](../../.agent/skills/team-pipeline/SKILL.md).

---

## 1. Ma Trận Phân Công Trách Nhiệm (RACI)

- **R (Responsible)**: Thực hiện | **A (Accountable)**: Nghiệm thu | **C (Consulted)**: Tham vấn | **I (Informed)**: Thông báo.

| Giai đoạn SDLC | User (PO) | Tech Lead | Sub-Team 1 (Discovery) | Sub-Team 2 (Architecture) | Sub-Team 3 (Dev Squad) | Sub-Team 4 (QA & Review) | Sub-Team 5 (Release) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **0. Discovery & PRD (Gate 1)** | **A** | C | **R** (`lead-ba`, `account-lead`, `uiux`) | I | I | I | I |
| **1. Architecture & Contracts (Gate 2)** | I | **A** | C | **R** (`system`, `security`, `tech-planner`) | C | C | I |
| **2. 2-Wave Core Engineering** | I | **A** | I | C | **R** (`db`, `frontend`, `backend`, `devops`) | I | I |
| **3. Automated QA & Review (Gate 3)** | I | **A** | I | I | C (Self-Healing) | **R** (`qa-tester`, `code-reviewer`) | I |
| **4. Release & Handover** | **A** | C | I | I | I | I | **R** (`release`, `writer`, `handover`) |

> ⚡ **Lean Matrix RACI (Chế độ Tinh gọn Mặc định - 7 Core Agents)**:
> - **Gate 1 (Discovery)**: Chịu trách nhiệm chính bởi `@lead-ba` (bao gồm Scope, Clarification Q&A, Gherkin PRD & UI Spec).
> - **Gate 2 (Architecture)**: Chịu trách nhiệm chính bởi `@tech-planner` (bao gồm Clean Architecture, ERD, STRIDE & Contract Matrix).
> - **Phase 2 (Engineering)**: 2-Wave Pipelined với `@db-dev` + `@frontend-dev` (Wave 1) $\rightarrow$ Handshake $\rightarrow$ `@backend-dev` (Wave 2).
> - **Gate 3 (QA & Review)**: Phối hợp nhịp nhàng giữa `@qa-tester` (Smoke Test) và `@code-reviewer` (Audit mã nguồn).
> - **Release**: Thực thi 1-chạm qua `make release` (tự động hóa gói phát hành, SHA256 và UAT checklist).

---

## 2. SLA Mục Tiêu & Ngân Sách Token

| Sub-Team | SLA Turnaround | Tỷ lệ Token | Model Tier | Tiêu chí Hoàn thành |
| :--- | :---: | :---: | :--- | :--- |
| **1. Discovery** | 1–2 lượt | 15% | `flash` / `pro` (BA) | Tối đa 1–3 câu hỏi P0; `prd.md` & `ui_ux_spec.md` đạt Gate 1. |
| **2. Architecture** | 1 lượt | 20% | `pro` | `plan.md`, `erd.mermaid`, `openapi.yaml`, STRIDE đạt Gate 2. |
| **3. Engineering** | 2 Wave gối đầu | 35% | `inherit` / `flash` (FE/DevOps) | `verify_ownership.py` + `verify_contracts.py` PASSED. |
| **4. QA & Review** | $\le 3$ vòng lặp | 20% | `flash` (QA) / `pro` (Review) | `smoke_test.py --strict` PASSED, coverage $\ge 80\%$, review $\ge 85/100$. |
| **5. Release** | 1 lượt | 10% | `flash_lite` / `flash` | `.zip` bundle, `RELEASE_MANIFEST.json`, `UAT_CHECKLIST.md`. |

---

## 3. Cơ Chế Phản Hồi & Quality Gates (3 Gates)

1. **Gate 1 (`review_gate_1_prd.md`)**: User duyệt PRD (Gherkin Given-When-Then) + Scope + UI/UX spec.
2. **Gate 2 (`review_gate_2_architecture.md`)**: Tech Lead duyệt Clean Architecture, ERD, `openapi.yaml` và Cross-Layer Data Contract Matrix (`snake_case` 100%).
3. **Wave Handshake & Self-Healing ($\le 3$ vòng)**:
   - Wave 1 chạy song song `db-dev` (`src/db/`) + `frontend-dev` (`src/frontend/`, mock mode + 5 UI states).
   - Lỗi từ QA được cắt gọn còn 15–25 dòng qua `scripts/parse_traceback.py` và gửi qua `send_message`. Quá 3 vòng kích hoạt Circuit Breaker hỏi User.
4. **Gate 3 (`review_gate_3_deploy.md`)**: Bắt buộc pass `python3 scripts/smoke_test.py --strict` (Zero-Tolerance) và Code Review $\ge 85/100$.
