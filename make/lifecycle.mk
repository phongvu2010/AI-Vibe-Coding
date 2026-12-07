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
	@$(PYTHON) -c "import sys; tag='$(or $(TAG),$(NAME))'; (print('❌ Vui lòng cung cấp tên snapshot cần khôi phục: make snapshot-restore TAG=<tên_snapshot> (hoặc NAME=<tên_snapshot>)'), sys.exit(1)) if not tag else print('🔄 Đang khôi phục mã nguồn từ bản chụp ' + tag + '...')"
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
	@$(PYTHON) -c "import datetime, pathlib, zipfile; bdir=pathlib.Path('dist/backups'); bdir.mkdir(parents=True, exist_ok=True); ts=datetime.datetime.now().strftime('%Y%m%d_%H%M%S'); zpath=bdir/f'backup_{ts}.zip'; skip={'node_modules','__pycache__','.next','.venv'}; zf=zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED); [zf.write(p) for root in ('src','docs','templates','config') if pathlib.Path(root).exists() for p in pathlib.Path(root).rglob('*') if p.is_file() and not any(s in p.parts for s in skip)]; zf.close(); print(f'✔ Đã tạo bản sao lưu an toàn tại: {zpath.as_posix()}')"

clean-project: backup
	@echo "🧹 Đang dọn sạch artifacts tạm để đón nhận đề bài mới..."
	@$(PYTHON) -c "import subprocess, sys; subprocess.call([sys.executable, 'scripts/checkpoint.py', 'save', '--phase', 'pre_clean', '--note', 'Lưu trạng thái trước khi reset dự án'])"
	@echo "✔ Đã tạo bản sao lưu an toàn!"
