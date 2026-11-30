.PHONY: help doctor setup ci dev dev-backend dev-frontend dev-mock test test-backend test-cov test-db test-all cov-html smoke smoke-strict \
        contracts verify-ownership migrations check-db check-network clean-skeleton restore-skeleton \
        typecheck typecheck-mobile check-frontend-build seed snapshot snapshot-dir snapshot-diff snapshot-restore snapshot-list release \
        docker-db docker-up docker-fullstack docker-build docker-build-frontend docker-build-backend docker-down docker-logs clean \
        frontend-status preset-vite preset-nextjs add-mobile status checkpoint-status sync gate-review gate-interactive checkpoint checkpoints resume restore backup \
        agents-check agents-list models mcp subteams test-orchestrator \
        check-contracts check-migrations setup-nextjs setup-vite setup-mobile \
        run-backend run-frontend venv install install-frontend install-mobile install-all mocks openapi telemetry task fast-track fast-track-check

# --- Tự động nhận diện Python & Môi trường ảo (.venv) đa nền tảng (macOS / Linux / Windows) ---
ifeq ($(OS),Windows_NT)
    DETECTED_VENV_PYTHON := $(firstword $(wildcard .venv/Scripts/python.exe) $(wildcard .venv/Scripts/python))
    SYSTEM_PYTHON := python
    VENV_PYTHON_BIN := .venv/Scripts/python.exe
else
    DETECTED_VENV_PYTHON := $(firstword $(wildcard .venv/bin/python3) $(wildcard .venv/bin/python))
    SYSTEM_PYTHON := python3
    VENV_PYTHON_BIN := .venv/bin/python
endif

ifeq ($(DETECTED_VENV_PYTHON),)
    PYTHON ?= $(SYSTEM_PYTHON)
else
    PYTHON ?= $(DETECTED_VENV_PYTHON)
endif

PROJECT ?= MotoCare_Upgrade
FILE ?= examples/sample_client_brief.md
PLATFORM ?= auto
GATE ?= 1
FEATURE ?= core-feature
PHASE ?= discovery
STATUS ?= APPROVED
NOTE ?= Checkpoint tự động
ID ?= latest
TASK ?= Sửa lỗi hoặc cập nhật tính năng
VERSION ?= 1.0.0
SLUG ?= core-feature
COV_FAIL_UNDER ?= 80

help:
	@echo "=========================================================================="
	@echo "          🚀 AI-VIBE-CODING — BỘ TỰ ĐỘNG HÓA 1-CHẠM CHO TECH LEAD         "
	@echo "=========================================================================="
	@echo "  make doctor           : Kiểm tra sức khỏe môi trường & Gate 3 readiness"
	@echo "  make setup / install  : Cài đặt toàn bộ dependencies (Python & Frontend)"
	@echo "  make dev              : Khởi chạy Fullstack Servers (FastAPI :8000 + Frontend :3000)"
	@echo "  make task TASK=\"...\"  : Kích hoạt Tactical Fast-Track (Contracts + Smoke Test)"
	@echo "  make test / smoke     : Chạy bộ kiểm thử tự động 8 tầng / 5 nhóm QA"
	@echo "  make ci               : Chạy local pipeline kiểm thử tương đương GitHub Actions"
	@echo "  make contracts        : Đối soát Hợp đồng Dữ liệu Đa tầng (100% snake_case)"
	@echo "  make migrations       : Kiểm tra toàn vẹn đồ thị Alembic Migration DAG"
	@echo "  make mocks            : Tự động sinh TypeScript Mock Fixtures từ OpenAPI spec"
	@echo "  make openapi          : Xuất đặc tả OpenAPI 3.0+ từ FastAPI backend"
	@echo "  make telemetry        : Báo cáo Telemetry chi phí token & tỷ lệ tiết kiệm"
	@echo "  make release          : Đóng gói bản phát hành (.zip, SHA256 checksums, UAT)"
	@echo "  make status / resume  : Xem trạng thái SDLC, Checkpoints & vị trí tiếp tục"
	@echo "=========================================================================="

# --- 🛠️ Day-0 Setup & Dependencies ---
setup:
	@echo "📦 Đang khởi tạo môi trường ảo và cài đặt dependencies..."
	@$(SYSTEM_PYTHON) -m venv .venv
	@$(VENV_PYTHON_BIN) -m pip install --upgrade pip
	@$(VENV_PYTHON_BIN) -m pip install -r requirements.txt
	@$(PYTHON) scripts/fix_venv.py

venv:
	@if [ ! -d ".venv" ]; then \
		echo "📦 Đang tạo môi trường ảo Python .venv..."; \
		$(SYSTEM_PYTHON) -m venv .venv; \
		$(VENV_PYTHON_BIN) -m pip install --upgrade pip 2>/dev/null || true; \
		$(VENV_PYTHON_BIN) -m pip install -r requirements.txt 2>/dev/null || true; \
	else \
		echo "ℹ️  Môi trường ảo '.venv' đã tồn tại."; \
	fi

install: setup
install-frontend:
	@npm --prefix src/frontend install
install-mobile:
	@npm --prefix src/mobile install
install-all: install install-frontend
fix-env:
	@$(PYTHON) scripts/fix_venv.py
doctor:
	@$(PYTHON) scripts/doctor.py

# --- 🚀 Development & Tooling ---
dev:
	@$(PYTHON) scripts/start_dev.py
dev-backend:
	@$(PYTHON) -m uvicorn src.backend.app.main:app --reload --port 8000
dev-frontend:
	@npm --prefix src/frontend run dev
dev-mock:
	@$(PYTHON) scripts/start_dev.py --mode mock
run-backend: dev-backend
run-frontend: dev-frontend
mocks:
	@$(PYTHON) scripts/generate_mocks.py
openapi:
	@$(PYTHON) scripts/generate_openapi.py
telemetry:
	@$(PYTHON) scripts/telemetry.py --dashboard

# --- 🧪 Testing & Quality Assurance ---
test:
	@$(PYTHON) -m pytest -v src/backend/tests src/db/tests tests
test-backend:
	@PYTHONPATH=src $(PYTHON) -m pytest src/backend/tests -v
test-cov:
	@$(PYTHON) -m pytest --cov=src/backend/app --cov=src/db/models --cov-report=term-missing --cov-fail-under=$(COV_FAIL_UNDER) src/backend/tests src/db/tests
test-db:
	@$(PYTHON) -m pytest src/db/tests -v 2>/dev/null || $(PYTHON) scripts/verify_migrations.py
test-orchestrator:
	@PYTHONPATH=. $(PYTHON) -m pytest tests -v
cov-html:
	@mkdir -p workspaces/artifacts/04_quality/htmlcov
	@$(PYTHON) -m pytest --cov=src/backend/app --cov=src/db/models --cov-report=html:workspaces/artifacts/04_quality/htmlcov --cov-fail-under=0 src/backend/tests src/db/tests
smoke:
	@$(PYTHON) scripts/smoke_test.py
smoke-strict:
	@$(PYTHON) scripts/smoke_test.py --strict
contracts:
	@$(PYTHON) scripts/verify_contracts.py
check-contracts: contracts
verify-ownership:
	@$(PYTHON) scripts/verify_ownership.py $(if $(AGENT),--agent $(AGENT),--check-tree)
migrations:
	@$(PYTHON) scripts/verify_migrations.py
check-migrations: migrations
check-db: migrations
test-wave1-handshake:
	@$(PYTHON) -m py_compile src/db/models/*.py 2>/dev/null || true
	@$(PYTHON) scripts/verify_contracts.py $(FEATURE)
handshake-gate: test-wave1-handshake

# --- 🌐 Client Quality & Typecheck ---
typecheck:
	@if [ -d "src/frontend" ]; then npm --prefix src/frontend run typecheck; fi
typecheck-mobile:
	@if [ -d "src/mobile" ]; then npm --prefix src/mobile run typecheck; fi
check-frontend-build:
	@if [ -f "src/frontend/package.json" ]; then \
		node -e "const pkg = require('./src/frontend/package.json'); if (!pkg.scripts) throw new Error('Missing scripts');"; \
		if [ -d "src/frontend/node_modules" ]; then npm --prefix src/frontend run typecheck; fi; \
	fi
test-frontend-unit:
	@if [ -f "scripts/run_tests.cjs" ]; then node scripts/run_tests.cjs; fi
test-frontend-e2e:
	@if [ -d "src/frontend" ]; then \
		if [ -f "src/frontend/scripts/run_e2e_tests.cjs" ]; then node src/frontend/scripts/run_e2e_tests.cjs; fi; \
		if [ -d "src/frontend/node_modules" ]; then npm --prefix src/frontend run typecheck; fi; \
	fi
test-e2e: test-frontend-e2e
test-frontend: test-frontend-unit test-frontend-e2e check-frontend-build
test-all: test-orchestrator smoke test-frontend-e2e check-contracts

# --- ⚡ Tactical Fast-Track ---
task: fast-track
fast-track:
	@echo "⚡ [FAST-TRACK] Đang thẩm định nhanh tác vụ: $(TASK)..."
	@$(PYTHON) -m ruff check src/
	@$(PYTHON) scripts/verify_contracts.py
	@$(PYTHON) -m pytest src/backend/tests src/db/tests -v
	@echo "✅ [FAST-TRACK PASSED] Tác vụ '$(TASK)' đã sẵn sàng commit!"
fast-track-check: fast-track

# --- 📦 Presets & Scaffolding ---
frontend-status:
	@$(PYTHON) scripts/setup_frontend.py --status
preset-vite:
	@$(PYTHON) scripts/setup_frontend.py --preset vite
setup-vite: preset-vite
preset-nextjs:
	@$(PYTHON) scripts/setup_frontend.py --preset nextjs
setup-nextjs: preset-nextjs
add-mobile:
	@$(PYTHON) scripts/setup_frontend.py --add-mobile
setup-mobile: add-mobile

# --- 🧠 AI Subagents & Gates ---
models:
	@$(PYTHON) -c "import yaml; d=yaml.safe_load(open('config/model_router.yaml', encoding='utf-8')); [print(f'  • {k:22s}: {v[\"tier\"]:10s} | {v.get(\"rationale\",\"\")}') for k, v in d.get('agents_allocation', {}).items()]"
mcp:
	@$(PYTHON) scripts/register_agents.py --validate
agents-check:
	@$(PYTHON) scripts/register_agents.py --validate
agents-list:
	@$(PYTHON) scripts/register_agents.py --list
subteams:
	@echo "=========================================================================="
	@echo "   🏛️ CƠ CẤU 5 SUB-TEAMS & 15 SUBAGENTS CỦA AI SOFTWARE HOUSE           "
	@echo "=========================================================================="
	@echo "  1. Discovery & Solutions    : @account-lead, @lead-ba, @uiux-designer"
	@echo "  2. Architecture & Planning : @system-architect, @security-architect, @tech-planner"
	@echo "  3. Core Engineering        : @db-dev, @frontend-dev, @backend-dev, @devops-engineer"
	@echo "  4. QA & Security Audit     : @qa-tester, @code-reviewer"
	@echo "  5. Release & Handover      : @release-engineer, @tech-writer, @handover-lead"
	@echo "  --- Tactical Agile ---     : @fast-track-squad"
	@echo "=========================================================================="
gate-interactive:
	@$(PYTHON) scripts/generate_gate_review.py --gate $(GATE) --feature $(FEATURE) --interactive
seed:
	@$(PYTHON) src/db/seeds/runner.py
release:
	@$(PYTHON) scripts/bundle_release.py $(SLUG) --version $(VERSION)

# --- 🐳 Docker & Containerization ---
docker-db:
	docker compose up -d db
docker-up:
	docker compose up --build -d
docker-fullstack:
	docker compose --profile fullstack up --build -d
docker-build-backend:
	docker build -f Dockerfile -t ai-vibe-backend:latest .
docker-build-frontend:
	docker build -f src/frontend/Dockerfile -t ai-vibe-frontend:latest src/frontend/
docker-build: docker-build-backend docker-build-frontend
docker-logs:
	docker compose logs -f
docker-down:
	docker compose --profile fullstack down

# --- 🧹 Housekeeping & CI Pipeline ---
clean:
	@$(PYTHON) vibe.py clean
clean-skeleton:
	@$(PYTHON) scripts/clean_skeleton.py --reset
restore-skeleton:
	@$(PYTHON) scripts/clean_skeleton.py --restore

ci:
	@echo "🚀 [CI] Đang chạy local CI pipeline..."
	@$(PYTHON) -m ruff check src/ scripts/ tests/
	@$(PYTHON) -c "import glob, yaml; [yaml.safe_load(open(p, encoding='utf-8')) for p in ['antigravity_workflow.yaml', *glob.glob('config/*.yaml')]]"
	@$(PYTHON) scripts/register_agents.py --validate
	@$(PYTHON) scripts/verify_ownership.py --check-tree --scan-secrets
	@$(PYTHON) scripts/verify_contracts.py
	@$(PYTHON) scripts/verify_migrations.py
	@$(PYTHON) -m pytest --cov=src/backend/app --cov=src/db/models --cov-fail-under=$(COV_FAIL_UNDER)
	@echo "✅ [CI PASSED] Toàn bộ kiểm tra chất lượng Python & Specs đã đạt chuẩn!"

include make/lifecycle.mk
