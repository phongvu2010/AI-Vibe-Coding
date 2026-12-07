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
    RAW_VENV_PYTHON := $(firstword $(wildcard .venv/Scripts/python.exe) $(wildcard .venv/Scripts/python))
    SYSTEM_PYTHON := python
    ifeq ($(findstring sh,$(notdir $(SHELL))),)
        DETECTED_VENV_PYTHON := $(subst /,\,$(RAW_VENV_PYTHON))
        VENV_PYTHON_BIN := .venv\Scripts\python.exe
    else
        DETECTED_VENV_PYTHON := $(RAW_VENV_PYTHON)
        VENV_PYTHON_BIN := .venv/Scripts/python.exe
    endif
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
	@$(SYSTEM_PYTHON) -c "import pathlib, subprocess, sys; v=pathlib.Path('.venv'); print('ℹ️  Môi trường ảo \'.venv\' đã tồn tại.') if v.exists() else (print('📦 Đang tạo môi trường ảo Python .venv...'), subprocess.run([sys.executable, '-m', 'venv', '.venv'], check=True))"
	@$(VENV_PYTHON_BIN) -c "import subprocess, sys; subprocess.call([sys.executable, '-m', 'pip', 'install', '--upgrade', 'pip']); subprocess.call([sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'])"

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
	@$(PYTHON) -c "import os, subprocess, sys; env=os.environ.copy(); env['PYTHONPATH']='src'; sys.exit(subprocess.call([sys.executable, '-m', 'pytest', 'src/backend/tests', '-v'], env=env))"
test-cov:
	@$(PYTHON) -m pytest --cov=src/backend/app --cov=src/db/models --cov-report=term-missing --cov-fail-under=$(COV_FAIL_UNDER) src/backend/tests src/db/tests
test-db:
	@$(PYTHON) -c "import pathlib, subprocess, sys; p=pathlib.Path('src/db/tests'); cmd=[sys.executable, '-m', 'pytest', 'src/db/tests', '-v'] if p.exists() and any(p.glob('test_*.py')) else [sys.executable, 'scripts/verify_migrations.py']; sys.exit(subprocess.call(cmd))"
test-orchestrator:
	@$(PYTHON) -c "import os, subprocess, sys; env=os.environ.copy(); env['PYTHONPATH']='.'; sys.exit(subprocess.call([sys.executable, '-m', 'pytest', 'tests', '-v'], env=env))"
cov-html:
	@$(PYTHON) -c "import pathlib; pathlib.Path('dist/coverage/htmlcov').mkdir(parents=True, exist_ok=True)"
	@$(PYTHON) -m pytest --cov=src/backend/app --cov=src/db/models --cov-report=html:dist/coverage/htmlcov --cov-fail-under=0 src/backend/tests src/db/tests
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
	@$(PYTHON) -c "import glob, py_compile; [py_compile.compile(f, doraise=True) for f in glob.glob('src/db/models/*.py')]"
	@$(PYTHON) scripts/verify_contracts.py $(FEATURE)
handshake-gate: test-wave1-handshake

# --- 🌐 Client Quality & Typecheck ---
typecheck:
	@$(PYTHON) -c "import pathlib, shutil, subprocess, sys; npm=shutil.which('npm'); sys.exit(subprocess.call([npm, '--prefix', 'src/frontend', 'run', 'typecheck'])) if pathlib.Path('src/frontend').is_dir() and npm else sys.exit(0)"
typecheck-mobile:
	@$(PYTHON) -c "import pathlib, shutil, subprocess, sys; npm=shutil.which('npm'); sys.exit(subprocess.call([npm, '--prefix', 'src/mobile', 'run', 'typecheck'])) if pathlib.Path('src/mobile').is_dir() and npm else sys.exit(0)"
check-frontend-build:
	@$(PYTHON) -c "import json, pathlib, shutil, subprocess, sys; p=pathlib.Path('src/frontend/package.json'); pkg=json.loads(p.read_text(encoding='utf-8')) if p.is_file() else None; assert pkg is None or 'scripts' in pkg, 'Missing scripts'; npm=shutil.which('npm'); sys.exit(subprocess.call([npm, '--prefix', 'src/frontend', 'run', 'typecheck'])) if p.is_file() and pathlib.Path('src/frontend/node_modules').is_dir() and npm else sys.exit(0)"
test-frontend-unit:
	@$(PYTHON) -c "import pathlib, shutil, subprocess, sys; f=pathlib.Path('src/frontend/run_tests.cjs'); node=shutil.which('node'); sys.exit(subprocess.call([node, str(f)])) if f.is_file() and node else sys.exit(0)"
test-frontend-e2e:
	@$(PYTHON) -c "import pathlib, shutil, subprocess, sys; d=pathlib.Path('src/frontend'); node=shutil.which('node'); npm=shutil.which('npm'); e2e=d/'scripts'/'run_e2e_tests.cjs'; rc=subprocess.call([node, str(e2e)]) if d.is_dir() and e2e.is_file() and node else 0; sys.exit(rc) if rc != 0 else sys.exit(subprocess.call([npm, '--prefix', 'src/frontend', 'run', 'typecheck']) if d.is_dir() and (d/'node_modules').is_dir() and npm else 0)"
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
	@$(PYTHON) -c "import yaml; d=yaml.safe_load(open('config/model_router.yaml', encoding='utf-8')); [print('  • %-22s: %-10s | %s' % (k, v['tier'], v.get('rationale', ''))) for k, v in d.get('agents_allocation', {}).items()]"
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
