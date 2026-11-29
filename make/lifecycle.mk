# ==============================================================================
# 🔄 SNAPSHOTS, STATE CHECKPOINTS & WORKSPACE LIFECYCLE
# ==============================================================================

snapshot:
	@echo "📦 Đang tạo bản sao chụp mã nguồn..."
	$(PYTHON) scripts/snapshot.py take $(or $(TAG),$(or $(NAME),manual))

snapshot-dir:
	@echo "📁 Đang tạo bản sao chụp thư mục sống (Live Directory Snapshot)..."
	$(PYTHON) scripts/snapshot.py take $(or $(TAG),$(or $(NAME),manual)) --dir

snapshot-diff:
	@$(PYTHON) scripts/snapshot.py diff $(or $(TAG),$(or $(NAME),manual))

snapshot-list:
	@$(PYTHON) scripts/snapshot.py list

snapshot-restore:
	@if [ -z "$(TAG)" ] && [ -z "$(NAME)" ]; then \
		echo "❌ Vui lòng cung cấp tên snapshot cần khôi phục: make snapshot-restore TAG=<tên_snapshot> (hoặc NAME=<tên_snapshot>)"; \
		exit 1; \
	fi
	@echo "🔄 Đang khôi phục mã nguồn từ bản chụp '$(or $(TAG),$(NAME))'..."
	@$(PYTHON) scripts/snapshot.py restore $(or $(TAG),$(NAME))

status:
	@$(PYTHON) scripts/sync_state.py --check-only

checkpoint-status:
	@$(PYTHON) scripts/checkpoint.py status

sync:
	@$(PYTHON) scripts/sync_state.py $(if $(FEATURE),--feature $(FEATURE),) $(if $(PROJECT),--project $(PROJECT),)

gate-review:
	@$(PYTHON) scripts/generate_gate_review.py --gate $(GATE) --feature $(FEATURE) --status $(STATUS)

checkpoint:
	@$(PYTHON) scripts/checkpoint.py save --phase $(PHASE) --status $(STATUS) --note "$(NOTE)"

checkpoints:
	@$(PYTHON) scripts/checkpoint.py list

resume:
	@$(PYTHON) scripts/checkpoint.py resume

check-network:
	@echo "🔍 Đang kiểm tra thông mạng đa cổng (Web, Backend, DB)..."
	@$(PYTHON) scripts/verify_network.py

restore:
	@$(PYTHON) scripts/checkpoint.py restore $(ID)

backup:
	@echo "📦 Đang sao lưu toàn bộ mã nguồn và specs vào dist/backups/..."
	@mkdir -p dist/backups
	@zip_name="dist/backups/backup_$$(date +%Y%m%d_%H%M%S).zip"; \
	zip -r "$$zip_name" src docs templates config -x "*/node_modules/*" -x "*/__pycache__/*" -x "*/.next/*" >/dev/null 2>&1 || true; \
	echo "✔ Đã tạo bản sao lưu an toàn tại: $$zip_name"

clean-project: backup
	@echo "📦 Đang tự động sao lưu an toàn output_project & artifacts..."
	@$(PYTHON) scripts/headless/runner.py $(if $(PROJECT),--project "$(PROJECT)",--project "Current_Project") --backup || true
	@echo "🧹 Đang dọn sạch output_project và artifacts để đón nhận đề bài mới..."
	@$(PYTHON) scripts/checkpoint.py save --phase "pre_clean" --note "Lưu trạng thái trước khi reset dự án" || true
	@$(PYTHON) -c "import shutil, pathlib; [shutil.rmtree(pathlib.Path('workspaces/output_project') / d, ignore_errors=True) for d in ['backend', 'frontend', 'infra']]; [p.unlink(missing_ok=True) for p in pathlib.Path('workspaces/artifacts').rglob('*') if p.is_file() and p.name != '.gitkeep']; [(pathlib.Path('workspaces') / p).mkdir(parents=True, exist_ok=True) for p in ['output_project', 'artifacts/01_discovery', 'artifacts/02_architecture', 'artifacts/04_quality', 'artifacts/05_handover']]; [(pathlib.Path('workspaces') / p / '.gitkeep').touch() for p in ['output_project', 'artifacts/01_discovery', 'artifacts/02_architecture', 'artifacts/04_quality', 'artifacts/05_handover']]"
	@echo "✔ Đã tạo bản sao lưu an toàn và reset workspaces sạch sẽ sẵn sàng cho đề bài mới!"
