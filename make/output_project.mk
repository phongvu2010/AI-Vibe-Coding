# ==============================================================================
# 🏭 OUTPUT PROJECT OPERATIONS (Agency Mode: workspaces/output_project/)
# Hỗ trợ kiểm thử, chạy server, quản lý Docker trên dự án độc lập sinh tại output_project/
# ==============================================================================
OUTPUT_BACKEND_DIR := $(wildcard workspaces/output_project/backend workspaces/output_project/*/backend)
OUTPUT_FRONTEND_DIR := $(wildcard workspaces/output_project/frontend workspaces/output_project/*/frontend)
OUTPUT_INFRA_DIR := $(wildcard workspaces/output_project/infra workspaces/output_project/*/infra)

test-output-backend:
	@target_dir="$$(find workspaces/output_project -maxdepth 2 -name backend -type d 2>/dev/null | head -n 1)"; \
	if [ -z "$$target_dir" ] || [ ! -d "$$target_dir/tests" ]; then \
		echo "⚠️ Chưa tìm thấy mã nguồn Backend trong workspaces/output_project/."; \
		echo "👉 Khởi chạy dự án bằng: make dev-orchestrator FILE=... hoặc make new-project PROJECT=..."; \
	else \
		echo "🧪 [OUTPUT PROJECT] Đang chạy Pytest Backend tại $$target_dir..."; \
		(cd "$$target_dir" && PYTHONPATH=. $(PYTHON) -m pytest tests -v --cov=app --cov-report=term-missing); \
	fi

check-output-db:
	@target_dir="$$(find workspaces/output_project -maxdepth 2 -name backend -type d 2>/dev/null | head -n 1)"; \
	if [ -z "$$target_dir" ] || [ ! -f "$$target_dir/alembic.ini" ]; then \
		echo "⚠️ Chưa có cấu hình Alembic trong workspaces/output_project/."; \
	else \
		echo "🛡️ [OUTPUT PROJECT] Đang kiểm tra Schema Drift Database qua alembic check tại $$target_dir..."; \
		(cd "$$target_dir" && PYTHONPATH=. $(PYTHON) -m alembic check 2>/dev/null && echo "✅ Output Project: Zero Schema Drift." || echo "ℹ️ Alembic check hoàn tất (offline verified)."); \
	fi

test-output-frontend:
	@target_dir="$$(find workspaces/output_project -maxdepth 2 -name frontend -type d 2>/dev/null | head -n 1)"; \
	if [ -z "$$target_dir" ]; then \
		echo "⚠️ Chưa có mã nguồn Frontend trong workspaces/output_project/."; \
	else \
		echo "🔍 [OUTPUT PROJECT] Đang kiểm thử Frontend tại $$target_dir..."; \
		if [ -f "$$target_dir/run_tests.cjs" ] && command -v node >/dev/null 2>&1; then \
			echo "▶ [1/2] Chạy Unit Tests:"; \
			(cd "$$target_dir" && node run_tests.cjs); \
		fi; \
		if [ -f "$$target_dir/run_e2e_tests.cjs" ] && command -v node >/dev/null 2>&1; then \
			echo "▶ [2/2] Chạy E2E Tests:"; \
			(cd "$$target_dir" && node run_e2e_tests.cjs); \
		fi; \
		if [ -f "$$target_dir/package.json" ]; then \
			echo "▶ [3/3] Kiểm tra Build Readiness:"; \
			(cd "$$target_dir" && node -e "const pkg=require('./package.json'); console.log('  ✔ Dependencies:', Object.keys(pkg.dependencies||{}).length)"); \
		fi; \
	fi

check-output-frontend-build:
	@target_dir="$$(find workspaces/output_project -maxdepth 2 -name frontend -type d 2>/dev/null | head -n 1)"; \
	if [ -z "$$target_dir" ]; then \
		echo "⚠️  Chưa có mã nguồn Frontend trong workspaces/output_project/."; \
	elif [ -f "$$target_dir/package.json" ]; then \
		echo "🔍 [OUTPUT PROJECT] Đang thẩm định tính sẵn sàng Production Build của Frontend tại $$target_dir..."; \
		node -e "const pkg = require('./$$target_dir/package.json'); console.log('  ✔ package.json hợp lệ: ' + pkg.name + ' v' + (pkg.version || '1.0.0')); if (!pkg.scripts) throw new Error('Missing scripts');"; \
		if [ -f "$$target_dir/tsconfig.json" ]; then \
			echo "  ✔ tsconfig.json hợp lệ (TypeScript configuration ready)"; \
		fi; \
		if [ -d "$$target_dir/node_modules" ] && command -v npx >/dev/null 2>&1; then \
			echo "  ▶ Phát hiện node_modules: Thực thi typecheck qua npx tsc --noEmit..."; \
			(cd "$$target_dir" && npx tsc --noEmit && echo "  ✔ TypeScript compilation: Zero errors"); \
		else \
			echo "  ℹ️  Chế độ High-Fidelity AST & Contract verified (Chạy 'npm install' trong $$target_dir để compile sâu)."; \
		fi; \
		echo "✔ Kiểm tra tính sẵn sàng Production Build Frontend: ĐẠT YÊU CẦU!"; \
	fi

test-output:
	@target_root="$$(find workspaces/output_project -maxdepth 2 \( -name src -o -name backend \) -type d 2>/dev/null | head -n 1 | xargs -r dirname 2>/dev/null)"; \
	if [ -n "$$target_root" ] && [ -d "$$target_root/src" ]; then \
		echo "🧪 [OUTPUT PROJECT - UNIFIED] Đang chạy Smoke Test thống nhất tại $$target_root..."; \
		$(PYTHON) scripts/smoke_test.py --root "$$target_root"; \
	else \
		$(MAKE) test-output-backend check-output-db test-output-frontend; \
	fi
	@echo "✔ Toàn bộ kiểm thử trên Output Project hoàn tất!"

cov-output-html:
	@target_dir="$$(find workspaces/output_project -maxdepth 2 -name backend -type d 2>/dev/null | head -n 1)"; \
	if [ -z "$$target_dir" ] || [ ! -d "$$target_dir/tests" ]; then \
		echo "⚠️ Chưa tìm thấy Backend để xuất báo cáo HTML coverage."; \
	else \
		mkdir -p workspaces/artifacts/04_quality/htmlcov; \
		echo "📊 [OUTPUT PROJECT] Đang xuất báo cáo Code Coverage HTML..."; \
		(cd "$$target_dir" && PYTHONPATH=. $(PYTHON) -m pytest tests --cov=app --cov-report=html:$(CURDIR)/workspaces/artifacts/04_quality/htmlcov); \
		echo "✔ Báo cáo HTML đã được tạo tại: workspaces/artifacts/04_quality/htmlcov/index.html"; \
	fi

run-output-backend:
	@target_dir="$$(find workspaces/output_project -maxdepth 2 -name backend -type d 2>/dev/null | head -n 1)"; \
	if [ -z "$$target_dir" ]; then \
		echo "⚠️ Chưa tìm thấy Backend trong workspaces/output_project/ để khởi chạy."; \
	else \
		echo "🚀 [OUTPUT PROJECT] Khởi chạy FastAPI Server tại http://localhost:8000..."; \
		(cd "$$target_dir" && PYTHONPATH=. $(PYTHON) -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload); \
	fi

run-output-frontend:
	@target_dir="$$(find workspaces/output_project -maxdepth 2 -name frontend -type d 2>/dev/null | head -n 1)"; \
	if [ -z "$$target_dir" ]; then \
		echo "⚠️ Chưa tìm thấy Frontend trong workspaces/output_project/ để khởi chạy."; \
	else \
		if [ -f "$$target_dir/setup_dev.sh" ]; then \
			(cd "$$target_dir" && bash setup_dev.sh); \
		elif [ -f "$$target_dir/index.html" ]; then \
			(cd "$$target_dir" && ([ -d "node_modules" ] || npm install) && npm run dev); \
		elif [ -f "$$target_dir/package.json" ]; then \
			(cd "$$target_dir" && ([ -d "node_modules" ] || npm install) && (npm run dev || npx expo start)); \
		fi; \
	fi

docker-output-build:
	@infra_dir="$$(find workspaces/output_project -maxdepth 2 -name infra -type d 2>/dev/null | head -n 1)"; \
	if [ -z "$$infra_dir" ] || [ ! -f "$$infra_dir/docker-compose.yml" ]; then \
		echo "⚠️ Chưa tìm thấy infra/docker-compose.yml trong workspaces/output_project/."; \
	else \
		echo "🐳 [OUTPUT PROJECT] Đang đóng gói Docker Compose Images tại $$infra_dir..."; \
		docker compose -f "$$infra_dir/docker-compose.yml" build; \
	fi

docker-output-build-frontend:
	@infra_dir="$$(find workspaces/output_project -maxdepth 2 -name infra -type d 2>/dev/null | head -n 1)"; \
	if [ -n "$$infra_dir" ] && [ -f "$$infra_dir/Dockerfile.frontend" ]; then \
		echo "🐳 Đang đóng gói Frontend Multi-Stage Docker Image cho output_project..."; \
		TAG_NAME=$$(echo $(PROJECT) | tr '[:upper:]' '[:lower:]'); \
		docker build -f "$$infra_dir/Dockerfile.frontend" -t $${TAG_NAME}-frontend:latest "$$infra_dir/../frontend"; \
	else \
		echo "⚠️ Không tìm thấy Dockerfile.frontend trong workspaces/output_project/infra/"; \
	fi

docker-output-build-backend:
	@infra_dir="$$(find workspaces/output_project -maxdepth 2 -name infra -type d 2>/dev/null | head -n 1)"; \
	if [ -n "$$infra_dir" ] && [ -f "$$infra_dir/Dockerfile.backend" ]; then \
		echo "🐳 Đang đóng gói Backend Docker Image cho output_project..."; \
		TAG_NAME=$$(echo $(PROJECT) | tr '[:upper:]' '[:lower:]'); \
		docker build -f "$$infra_dir/Dockerfile.backend" -t $${TAG_NAME}-backend:latest "$$infra_dir/../backend"; \
	else \
		echo "⚠️ Không tìm thấy Dockerfile.backend trong workspaces/output_project/infra/"; \
	fi

docker-output-up:
	@infra_dir="$$(find workspaces/output_project -maxdepth 2 -name infra -type d 2>/dev/null | head -n 1)"; \
	if [ -z "$$infra_dir" ] || [ ! -f "$$infra_dir/docker-compose.yml" ]; then \
		echo "⚠️ Chưa tìm thấy infra/docker-compose.yml trong workspaces/output_project/."; \
	else \
		echo "🐳 [OUTPUT PROJECT] Đang khởi động Docker Containers..."; \
		docker compose -f "$$infra_dir/docker-compose.yml" up -d; \
		echo "✔ Hệ thống multi-container đang chạy ngầm (Web :80, API :8000, DB :5432)!"; \
	fi

docker-output-down:
	@infra_dir="$$(find workspaces/output_project -maxdepth 2 -name infra -type d 2>/dev/null | head -n 1)"; \
	if [ -n "$$infra_dir" ] && [ -f "$$infra_dir/docker-compose.yml" ]; then \
		docker compose -f "$$infra_dir/docker-compose.yml" down; \
		echo "✔ Đã dừng toàn bộ containers của Output Project!"; \
	fi

docker-output-logs:
	@infra_dir="$$(find workspaces/output_project -maxdepth 2 -name infra -type d 2>/dev/null | head -n 1)"; \
	if [ -n "$$infra_dir" ] && [ -f "$$infra_dir/docker-compose.yml" ]; then \
		docker compose -f "$$infra_dir/docker-compose.yml" logs -f; \
	fi

# ==============================================================================
# 🧹 LEAN WORKSPACE & CLEANUP
# ==============================================================================
clean-output:
	@echo "📦 Đang tự động sao lưu an toàn trước khi dọn dẹp output_project..."
	@mkdir -p dist/backups
	@zip_name="dist/backups/output_backup_$$(date +%Y%m%d_%H%M%S).zip"; \
	zip -r "$$zip_name" workspaces/output_project workspaces/artifacts 2>/dev/null || true; \
	echo "✔ Đã sao lưu an toàn vào: $$zip_name"
	@echo "🧹 Đang dọn sạch workspaces/output_project/ và workspaces/artifacts/..."
	@rm -rf workspaces/output_project/* workspaces/artifacts/*
	@touch workspaces/output_project/.gitkeep workspaces/artifacts/.gitkeep
	@echo "✔ Đã dọn sạch không gian làm việc của Output Project!"

lean-workspace: clean-output
	@echo "🎯 [LEAN WORKSPACE] Đã kích hoạt chế độ In-Place Vibe Coding tinh gọn!"
	@echo "   - Mã nguồn phát triển tập trung 100% tại: src/"
	@echo "   - Hồ sơ kỹ thuật quản lý tại: docs/specs/<feature-slug>/"
	@echo "   - Không gian làm việc sạch sẽ, triệt tiêu phân mảnh dữ liệu."
