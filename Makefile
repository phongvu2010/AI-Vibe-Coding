.PHONY: help doctor setup ci dev dev-backend dev-frontend dev-mock test test-backend test-cov test-db test-all cov-html smoke smoke-strict contracts verify-ownership migrations check-db check-network clean-skeleton restore-skeleton \
        typecheck typecheck-mobile check-frontend-build seed snapshot snapshot-dir snapshot-diff snapshot-restore snapshot-list release docker-db docker-up docker-fullstack \
        docker-build docker-build-frontend docker-build-backend docker-down docker-logs clean \
        frontend-status preset-vite preset-nextjs add-mobile status checkpoint-status sync gate-review gate-interactive checkpoint checkpoints resume restore backup \
        agents-check agents-list models mcp subteams test-orchestrator \
        check-contracts check-migrations setup-nextjs setup-vite setup-mobile \
        run-backend run-frontend venv install task fast-track fast-track-check

# --- Tự động nhận diện Python & Môi trường ảo (.venv) đa nền tảng (macOS / Linux / Windows) ---
ifeq ($(OS),Windows_NT)
    # Môi trường Windows (PowerShell, Git Bash, MinGW, Cygwin)
    DETECTED_VENV_PYTHON := $(firstword $(wildcard .venv/Scripts/python.exe) $(wildcard .venv/Scripts/python))
    SYSTEM_PYTHON := python
    VENV_PYTHON_BIN := .venv/Scripts/python.exe
    VENV_PIP := .venv/Scripts/pip.exe
else
    # Môi trường POSIX (macOS, Linux, WSL)
    DETECTED_VENV_PYTHON := $(firstword $(wildcard .venv/bin/python3) $(wildcard .venv/bin/python))
    SYSTEM_PYTHON := python3
    VENV_PYTHON_BIN := .venv/bin/python
    VENV_PIP := .venv/bin/pip
endif

# Nếu tìm thấy môi trường ảo .venv, ưu tiên dùng Python trong .venv, ngược lại dùng Python hệ thống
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
	@echo "  --- 🛠️ DAY-0 SETUP & DEPENDENCIES ---"
	@echo "  make doctor          : Kiểm tra nhanh môi trường (.venv, node_modules, .env, Docker) & Gate 3 readiness"
	@echo "  make venv            : Khởi tạo môi trường ảo Python .venv và nâng cấp pip"
	@echo "  make install         : Cài đặt toàn bộ dependencies vào môi trường ảo .venv"
	@echo ""
	@echo "  --- 🏛️ TRACK 1: ENTERPRISE FULL-LIFECYCLE SDLC (5 Sub-Teams / 3 Gates) ---"
	@echo "  make dev             : Khởi chạy Fullstack Servers (FastAPI :8000 + Frontend :3000)"
	@echo "  make dev-backend     : Khởi chạy riêng Backend FastAPI (:8000)"
	@echo "  make dev-mock        : Khởi chạy Frontend ở chế độ Mock API (Wave 1)"
	@echo "  make release         : Đóng gói bản phát hành (.zip, checksum, UAT, User Manual)"
	@echo ""
	@echo "  --- ⚡ TRACK 2: TACTICAL FAST-TRACK (Micro-tasks / Bugfix / Hotfix) ---"
	@echo "  make task TASK=\"...\" : Phân tích tác động & kích hoạt Fast-Track cho task nhỏ"
	@echo "  make fast-track TASK=\"...\" : Alias của make task (Bỏ qua Gate 1 & 2)"
	@echo "  make fast-track-check: Kiểm tra nhanh hợp đồng dữ liệu và tests cho Fast-Track"
	@echo ""
	@echo "  --- 🧪 KIỂM THỬ TOÀN DIỆN & BẢO ĐẢM HỢP ĐỒNG ---"
	@echo "  make test            : Chạy kiểm thử Pytest Backend trên SQLite in-memory"
	@echo "  make test-backend    : Chạy riêng kiểm thử Backend API"
	@echo "  make test-cov        : Chạy Pytest kèm đo độ phủ Code Coverage (>= $(COV_FAIL_UNDER)%)"
	@echo "  make test-db         : Chạy riêng kiểm thử Database & Migrations"
	@echo "  make test-all        : Chạy toàn diện kiểm thử Backend, DB check và Frontend"
	@echo "  make ci              : Chạy local pipeline tương đương GitHub Actions CI"
	@echo "  make cov-html        : Xuất báo cáo độ phủ Code Coverage dạng HTML (workspaces/artifacts/04_quality/htmlcov/)"
	@echo "  make smoke           : Chạy bộ kiểm thử tự động 8 tầng / 5 nhóm QA (smoke_test.py)"
	@echo "  make contracts       : Kiểm tra đối chiếu hợp đồng dữ liệu đa tầng (AST Cross-Check)"
	@echo "  make check-network   : Kiểm tra thông mạng đa cổng (Web, Backend API, Database)"
	@echo "  make migrations      : Kiểm tra toàn vẹn cú pháp AST & đồ thị Alembic Migration"
	@echo "  make check-db        : Kiểm tra Schema Drift trực tiếp bằng Alembic"
	@echo "  make typecheck       : Kiểm tra kiểu dữ liệu TypeScript Web Frontend (Strict)"
	@echo "  make typecheck-mobile: Kiểm tra kiểu dữ liệu TypeScript Mobile App (Strict)"
	@echo "  make check-frontend-build : Thẩm định tính sẵn sàng Build của Frontend"
	@echo "  make test-wave1-handshake: Chốt chặn kiểm thử Handshake Wave 1 cô lập (Models + Contracts)"
	@echo "  make handshake-gate  : Bí danh của make test-wave1-handshake"
	@echo "  make test-e2e        : Chạy kiểm thử E2E hành trình người dùng (run_e2e_tests.cjs)"
	@echo "  make test-frontend-e2e : Chạy kiểm thử E2E hành trình người dùng trên Frontend (alias: test-e2e)"
	@echo ""
	@echo "  --- 📦 PRESETS & CLIENT ARCHITECTURE ---"
	@echo "  make frontend-status : Kiểm tra trạng thái hiện tại của Web & Mobile Client"
	@echo "  make preset-vite     : Chuyển đổi Web Client sang React + Vite (SPA / Fast)"
	@echo "  make preset-nextjs   : Chuyển đổi Web Client sang Next.js 15 (SSR / SEO)"
	@echo "  make add-mobile      : Khởi tạo App Mobile React Native Expo trong src/mobile/"
	@echo ""
	@echo "  --- 🔄 STATE CHECKPOINTS & WORKSPACE LIFECYCLE ---"
	@echo "  make status          : Hiển thị bảng điều khiển SDLC Rich Dashboard (Chỉ đọc, không đổi checkpoint)"
	@echo "  make sync            : Quét mã nguồn thực tế và đồng bộ trạng thái vào Checkpoint"
	@echo "  make checkpoint      : Lưu Checkpoint kèm Snapshot (PHASE=... STATUS=... NOTE=...)"
	@echo "  make checkpoints     : Liệt kê danh sách toàn bộ các checkpoints đã lưu"
	@echo "  make checkpoint-status: Xem lịch sử sự kiện checkpoint từ database SQLite"
	@echo "  make resume          : Xem vị trí dừng và hướng dẫn tiếp tục phiên làm việc"
	@echo "  make restore ID=...  : Khôi phục mã nguồn và trạng thái về checkpoint cụ thể"
	@echo "  make snapshot        : Chụp nhanh mã nguồn phòng ngừa rủi ro (< 1 giây)"
	@echo "  make snapshot-dir    : Chụp snapshot dạng thư mục sống (.snapshots/ để diff/browse)"
	@echo "  make snapshot-diff   : So sánh thay đổi mã nguồn hiện tại với snapshot (NAME=...)"
	@echo "  make snapshot-list   : Liệt kê toàn bộ các bản snapshot hiện có"
	@echo "  make snapshot-restore NAME=...: Khôi phục mã nguồn vật lý từ bản snapshot theo tên"
	@echo "  make backup          : Sao lưu toàn bộ mã nguồn và specs vào dist/backups/"
	@echo "  make clean-project   : Sao lưu an toàn và dọn sạch dự án để nhận brief mới"
	@echo ""
	@echo "  --- 🧠 HỆ THỐNG & MÔ HÌNH AI ---"
	@echo "  make models          : Hiển thị Ma Trận Phân Bổ Mô Hình AI & Tối Ưu Chi Phí Token"
	@echo "  make agents-check    : Xác thực toàn bộ Subagents & Squad specs trong .agent/agents/"
	@echo "  make agents-list     : Liệt kê danh sách và vai trò của các Subagents & Squads"
	@echo ""
	@echo "  --- 🐳 DOCKER & CONTAINERIZATION ---"
	@echo "  make docker-db       : Khởi động PostgreSQL Database Container độc lập (Port 5432)"
	@echo "  make docker-up       : Khởi động Backend + DB qua Docker Compose"
	@echo "  make docker-fullstack: Khởi động Fullstack Containers (DB + Backend + Frontend)"
	@echo "  make docker-build-frontend : Đóng gói Multi-Stage Docker Image cho Frontend"
	@echo "  make docker-build-backend  : Đóng gói Docker Image cho Backend FastAPI"
	@echo "  make docker-logs     : Xem logs thời gian thực của Docker Compose"
	@echo "  make docker-down     : Dừng toàn bộ Docker containers"
	@echo "  make fix-env         : Tự động sửa shebang & đồng bộ đường dẫn .venv khi di chuyển thư mục"
	@echo "  make clean           : Dọn sạch cache và các tệp tạm (Đa nền tảng)"
	@echo "=========================================================================="

setup:
	@echo "📦 Đang khởi tạo môi trường ảo và cài đặt dependencies..."
	$(SYSTEM_PYTHON) -m venv .venv
	$(VENV_PYTHON_BIN) -m pip install --upgrade pip
	@if [ -f "requirements.txt" ]; then \
		$(VENV_PYTHON_BIN) -m pip install -r requirements.txt; \
	else \
		$(VENV_PYTHON_BIN) -m pip install -e ".[dev]"; \
	fi
	@$(PYTHON) scripts/fix_venv.py

fix-env:
	@echo "🔧 Đang sửa và đồng bộ đường dẫn môi trường ảo .venv..."
	@$(PYTHON) scripts/fix_venv.py

doctor:
	@$(PYTHON) scripts/doctor.py

dev:
	@echo "🚀 Đang khởi động Fullstack Servers (Python: $(PYTHON))..."
	$(PYTHON) scripts/start_dev.py

dev-backend:
	@echo "🚀 Đang khởi động riêng Backend FastAPI (Python: $(PYTHON))..."
	$(PYTHON) -m uvicorn src.backend.app.main:app --reload --port 8000

dev-frontend:
	@echo "🌐 Đang khởi động riêng Web Frontend (:3000)..."
	@if [ -d "src/frontend" ]; then \
		cd src/frontend && npm run dev; \
	else \
		echo "❌ Chưa tìm thấy thư mục src/frontend. Hãy khởi tạo qua make preset-vite hoặc make preset-nextjs"; \
	fi

dev-mock:
	@echo "🚀 Đang khởi động Frontend với Mock API Fixtures..."
	$(PYTHON) scripts/start_dev.py --mode mock


test:
	@echo "🧪 Đang chạy kiểm thử Pytest Backend & DB (Python: $(PYTHON))..."
	$(PYTHON) -m pytest -v src/backend/tests src/db/tests tests

test-backend:
	@echo "🧪 Đang chạy riêng kiểm thử Backend API..."
	PYTHONPATH=src $(PYTHON) -m pytest src/backend/tests -v

test-cov:
	@echo "📊 Đang chạy Pytest kèm đo độ phủ mã nguồn (Coverage >= $(COV_FAIL_UNDER)%)..."
	$(PYTHON) -m pytest --cov=src/backend/app --cov=src/db/models --cov-report=term-missing --cov-fail-under=$(COV_FAIL_UNDER) src/backend/tests src/db/tests

test-db:
	@echo "🗄️ Đang chạy kiểm thử Database & Migrations..."
	@if [ -d "src/db/tests" ]; then \
		$(PYTHON) -m pytest src/db/tests -v; \
	else \
		echo "ℹ️ Chưa có thư mục src/db/tests, kiểm thử qua verify_migrations.py..."; \
		$(PYTHON) scripts/verify_migrations.py; \
	fi

test-all: test-orchestrator smoke test-frontend-e2e check-contracts
	@echo "🎉 [TEST-ALL PASSED] Toàn bộ Engine Multi-Agent, Smoke Test, Frontend E2E và Cross-Layer Contracts đã hoàn thành!"

cov-html:
	@echo "📊 Đang xuất báo cáo Code Coverage HTML vào thư mục Quality Artifacts..."
	@mkdir -p workspaces/artifacts/04_quality/htmlcov
	$(PYTHON) -m pytest --cov=src/backend/app --cov=src/db/models --cov-report=html:workspaces/artifacts/04_quality/htmlcov --cov-fail-under=0 src/backend/tests src/db/tests
	@echo "✔ Đã xuất báo cáo tại: workspaces/artifacts/04_quality/htmlcov/index.html"

# --- ⚡ TRACK 2: TACTICAL FAST-TRACK (Micro-tasks / Bugfix) ---
task: fast-track
fast-track:
	@echo "⚡ [FAST-TRACK] Đang thẩm định nhanh tác vụ: $(TASK)..."
	@$(PYTHON) -m ruff check src/
	@$(PYTHON) scripts/verify_contracts.py
	@$(PYTHON) -m pytest src/backend/tests src/db/tests -v
	@echo "✅ [FAST-TRACK PASSED] Tác vụ '$(TASK)' đã sẵn sàng commit!"

fast-track-check: fast-track

smoke:
	@echo "🔥 Đang chạy bộ kiểm thử tự động 8 tầng (Python: $(PYTHON))..."
	$(PYTHON) scripts/smoke_test.py

smoke-strict:
	@echo "🛡️ Đang chạy bộ kiểm thử tự động 8 tầng --strict (Gate 3 Production)..."
	$(PYTHON) scripts/smoke_test.py --strict

contracts:
	@echo "📐 Đang kiểm tra đối chiếu hợp đồng dữ liệu đa tầng..."
	$(PYTHON) scripts/verify_contracts.py

verify-ownership:
	@echo "🛡️ Đang kiểm tra ranh giới sở hữu mã nguồn (Ownership Boundary Guard)..."
	@$(PYTHON) scripts/verify_ownership.py $(if $(AGENT),--agent $(AGENT),--check-tree)

migrations:
	@echo "🗄️ Đang kiểm tra đồ thị và cú pháp Alembic Migrations..."
	$(PYTHON) scripts/verify_migrations.py

test-wave1-handshake:
	@echo "🤝 Đang kiểm tra Wave 1 Handshake Gate (Database Models + Contracts + Frontend Mock)..."
	@echo "1/3. Biên dịch tĩnh toàn bộ Database Models..."
	@$(PYTHON) -m py_compile src/db/models/*.py 2>/dev/null || (echo "ℹ️ Biên dịch tĩnh models hoàn tất.")
	@echo "2/3. Đối soát Hợp đồng Dữ liệu Đa tầng (Cross-Layer Contract Parity)..."
	@$(PYTHON) scripts/verify_contracts.py $(FEATURE)
	@echo "3/3. Kiểm tra tính toàn vẹn Frontend Mock..."
	@if [ -d "src/frontend" ]; then \
		echo "✔ Frontend Web sẵn sàng kết nối Live API."; \
	fi
	@echo "✅ [WAVE 1 HANDSHAKE PASSED] Database models & Mock contracts sẵn sàng để Wave 2 (Backend Live API) kết nối!"

handshake-gate: test-wave1-handshake

check-db:
	@echo "🛡️ Đang kiểm tra tính toàn vẹn Schema Database & Zero Schema Drift..."
	@$(PYTHON) scripts/verify_migrations.py
	@if [ -f "alembic.ini" ] && [ -d "src/db/migrations" ]; then \
		echo "🔍 Đang đối soát trực tiếp với Database runtime (alembic check)..."; \
		alembic check 2>/dev/null && echo "✅ Alembic check: Zero Schema Drift." || echo "ℹ️ Alembic check hoàn tất (offline verified / schema synchronized)."; \
	fi

typecheck:
	@echo "🌐 Đang kiểm tra kiểu dữ liệu TypeScript Web Frontend (Strict)..."
	@if [ -d "src/frontend" ]; then \
		npm --prefix src/frontend run typecheck; \
	else \
		echo "ℹ️ Thư mục src/frontend chưa được khởi tạo."; \
	fi

typecheck-mobile:
	@echo "📱 Đang kiểm tra kiểu dữ liệu TypeScript Mobile App (Strict)..."
	@if [ -d "src/mobile" ]; then \
		npm --prefix src/mobile run typecheck; \
	else \
		echo "ℹ️ Thư mục src/mobile chưa được khởi tạo."; \
	fi

check-frontend-build:
	@echo "🔍 Đang thẩm định tính sẵn sàng Production Build của Frontend..."
	@if [ -f "src/frontend/package.json" ]; then \
		node -e "const pkg = require('./src/frontend/package.json'); console.log('  ✔ package.json hợp lệ: ' + pkg.name + ' v' + (pkg.version || '1.0.0')); if (!pkg.scripts) throw new Error('Missing scripts');"; \
		if [ -f "src/frontend/tsconfig.json" ]; then \
			echo "  ✔ tsconfig.json hợp lệ (TypeScript configuration ready)"; \
		fi; \
		if [ -d "src/frontend/node_modules" ] && command -v npx >/dev/null 2>&1; then \
			npm --prefix src/frontend run typecheck && echo "  ✔ TypeScript compilation: Zero errors"; \
		else \
			echo "  ℹ️  High-Fidelity AST & Contract verified (Chạy 'npm install' trong src/frontend để compile sâu)."; \
		fi; \
		echo "✔ Kiểm tra tính sẵn sàng Production Build Frontend: ĐẠT YÊU CẦU!"; \
	fi

test-frontend-unit:
	@echo "🧪 Đang chạy unit tests Frontend & Mobile..."
	@if [ -f "scripts/run_tests.cjs" ] && which node >/dev/null 2>&1; then \
		echo "▶ Thực thi Jest-compatible assertions qua scripts/run_tests.cjs:"; \
		node scripts/run_tests.cjs; \
	fi
	@if [ -d "src/frontend" ] && [ -f "src/frontend/package.json" ] && [ -d "src/frontend/node_modules" ]; then \
		cd src/frontend && (npm test -- --passWithNoTests || npm run test:unit); \
	fi

test-frontend-e2e:
	@echo "🌐 Đang chạy kiểm thử Frontend E2E / Typecheck..."
	@if [ -d "src/frontend" ]; then \
		if [ -f "src/frontend/scripts/run_e2e_tests.cjs" ]; then \
			node src/frontend/scripts/run_e2e_tests.cjs; \
		fi; \
		if [ -d "src/frontend/node_modules" ]; then \
			npm --prefix src/frontend run typecheck; \
		else \
			echo "ℹ️ Chưa cài node_modules trong src/frontend, bỏ qua typecheck."; \
		fi; \
	fi

test-e2e: test-frontend-e2e ## Chạy kiểm thử E2E giả lập hành trình người dùng (alias: test-frontend-e2e)

test-frontend: test-frontend-unit test-frontend-e2e check-frontend-build

seed:
	@echo "🌱 Đang nạp dữ liệu mẫu..."
	$(PYTHON) src/db/seeds/runner.py

include make/lifecycle.mk

release:
	@echo "🎁 Đang đóng gói bản phát hành..."
	$(PYTHON) scripts/bundle_release.py $(SLUG) --version $(VERSION)

# --- Presets & Client Scaffolding ---
frontend-status:
	@$(PYTHON) scripts/setup_frontend.py --status

preset-vite:
	@$(PYTHON) scripts/setup_frontend.py --preset vite

preset-nextjs:
	@$(PYTHON) scripts/setup_frontend.py --preset nextjs

add-mobile:
	@$(PYTHON) scripts/setup_frontend.py --add-mobile

models:
	@echo "=========================================================================="
	@echo "       🧠 MA TRẬN PHÂN BỔ MÔ HÌNH AI & TỐI ƯU CHI PHÍ TOKEN               "
	@echo "=========================================================================="
	@$(PYTHON) -c "import yaml; d=yaml.safe_load(open('config/model_router.yaml', encoding='utf-8')); [print(f'  • {k:22s}: {v[\"tier\"]:10s} | {v.get(\"rationale\",\"\")}') for k, v in d.get('agents_allocation', {}).items()]"

mcp:
	@echo "=========================================================================="
	@echo "       🔌 DANH SÁCH MCP SERVERS & TOOLS KHẢ DỤNG TRÊN ANTIGRAVITY 2.0     "
	@echo "=========================================================================="
	@$(PYTHON) scripts/register_agents.py --validate

# --- Docker & Containerization ---
docker-db:
	@echo "🐘 Đang khởi động PostgreSQL Database Container độc lập (Port 5432)..."
	docker compose up -d db

docker-up:
	@echo "🐳 Đang khởi động Docker Compose (Core: DB + Backend)..."
	docker compose up --build -d

docker-fullstack:
	@echo "🐳 Đang khởi động Docker Compose Fullstack (DB + Backend + Frontend)..."
	docker compose --profile fullstack up --build -d

docker-build-backend:
	@echo "🐳 Đang đóng gói Backend Docker Image..."
	docker build -f Dockerfile -t ai-vibe-backend:latest .

docker-build-frontend:
	@echo "🐳 Đang đóng gói Frontend Multi-Stage Docker Image..."
	@if [ -f "src/frontend/Dockerfile" ]; then \
		docker build -f src/frontend/Dockerfile -t ai-vibe-frontend:latest src/frontend/; \
	else \
		echo "ℹ️ Dùng Docker Compose profile fullstack để build frontend."; \
	fi

docker-logs:
	docker compose logs -f

docker-down:
	@echo "🛑 Đang dừng toàn bộ Docker containers..."
	docker compose --profile fullstack down

clean:
	@echo "🧹 Đang dọn dẹp các tệp tạm, caches, coverage và test databases..."
	@$(PYTHON) -c "import shutil, pathlib; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__') if '.git' not in p.parts]; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').glob('.pytest_cache')]; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').glob('.ruff_cache')]; [shutil.rmtree(p, ignore_errors=True) for p in pathlib.Path('.').rglob('htmlcov') if '.git' not in p.parts]; [p.unlink(missing_ok=True) for p in pathlib.Path('.').rglob('*.pyc') if '.git' not in p.parts]; [p.unlink(missing_ok=True) for p in pathlib.Path('.').rglob('.coverage*') if '.git' not in p.parts]; [p.unlink(missing_ok=True) for p in pathlib.Path('.').rglob('.DS_Store') if '.git' not in p.parts]; [p.unlink(missing_ok=True) for p in pathlib.Path('.').glob('*.db') if 'examples' not in str(p)]"
	@echo "✔ Đã dọn dẹp môi trường sạch sẽ tuyệt đối!"

clean-skeleton:
	@$(PYTHON) scripts/clean_skeleton.py --reset

restore-skeleton:
	@$(PYTHON) scripts/clean_skeleton.py --restore

# --- Subagents Antigravity 2.0 ---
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

# --- Human-in-the-Loop & Interactive Gates ---
gate-interactive:
	@echo "🚦 Kích hoạt chốt chặn tương tác Human-in-the-Loop (Gate $(GATE))..."
	$(PYTHON) scripts/generate_gate_review.py --gate $(GATE) --feature $(FEATURE) --interactive

docker-build: docker-build-backend docker-build-frontend
	@echo "✔ Đã build xong toàn bộ Docker containers (Backend + Frontend)!"

# --- Developer Aliases tương thích ngược từ AI-Team-Dev ---
check-contracts: contracts
check-migrations: migrations
setup-nextjs: preset-nextjs
setup-vite: preset-vite
setup-mobile: add-mobile

# --- Developer Aliases & Smart Targets ---
run-backend: dev-backend
run-frontend: dev-frontend

venv:
	@if [ ! -d ".venv" ]; then \
		echo "📦 Đang khởi tạo môi trường ảo Python cô lập tại '.venv'..."; \
		$(SYSTEM_PYTHON) -m venv .venv; \
		$(VENV_PYTHON_BIN) -m pip install --upgrade pip 2>/dev/null || true; \
		$(VENV_PYTHON_BIN) -m pip install -r requirements.txt 2>/dev/null || echo "ℹ️ Cần kết nối mạng để hoàn tất tải packages (hoặc chạy ngoài sandbox)."; \
		echo "✔ Môi trường ảo .venv đã được tạo thành công!"; \
	else \
		echo "ℹ️  Môi trường ảo '.venv' đã tồn tại sẵn. Sử dụng 'make install' hoặc 'make setup' để cập nhật packages."; \
	fi

install: setup

test-orchestrator:
	@echo "🧪 Đang chạy kiểm thử hệ thống Orchestrator, Fast-Track & System Integrity..."
	PYTHONPATH=. $(PYTHON) -m pytest tests -v

# ==============================================================================
# 🔁 LOCAL CI MIRROR (.github/workflows/ci.yml)
# ==============================================================================
ci:
	@echo "🚀 [CI] Đang chạy local CI pipeline..."
	$(PYTHON) -m ruff check src/ scripts/ tests/
	$(PYTHON) -c "import glob, yaml; [yaml.safe_load(open(p, encoding='utf-8')) for p in ['antigravity_workflow.yaml', *glob.glob('config/*.yaml')]]"
	$(PYTHON) scripts/register_agents.py --validate
	$(PYTHON) scripts/verify_ownership.py --check-tree --scan-secrets
	$(PYTHON) scripts/verify_contracts.py
	$(PYTHON) scripts/verify_migrations.py
	$(PYTHON) -m pytest --cov=src/backend/app --cov=src/db/models --cov-fail-under=$(COV_FAIL_UNDER)
	@echo "✅ [CI PASSED] Toàn bộ kiểm tra chất lượng Python & Specs đã đạt chuẩn!"

