# 📂 ARTIFACTS DIRECTORY (HEADLESS RUNNER & EPHEMERAL REPORTS)

> **Canonical Artifact Location (SSOT):** Trong quy trình **Antigravity 2.0 Native Orchestration**, toàn bộ tài liệu thiết kế, đặc tả và báo cáo kiểm định (`prd.md`, `plan.md`, `test-report.md`, `test_summary.json`, `review-report.md`, `uat_checklist.md`) được lưu tập trung tại **`docs/specs/<feature-slug>/`** (xem [ADR-001](../../docs/company/ADR-001-control-plane-and-artifacts.md)).

Thư mục `workspaces/artifacts/` chỉ được sử dụng cho:
- **Headless CI/CD & Python Runner (`scripts/runner.py`)** trong chế độ Agency Mode (`workspaces/output_project/`).
- **Báo cáo tạm sinh bởi công cụ**, ví dụ `04_quality/htmlcov/` từ `make cov-html`.

> 💡 **Gợi ý:** Xem bộ specs chuẩn mới nhất tại [`docs/specs/motocare-booking/`](../../docs/specs/motocare-booking/) hoặc bộ artifacts tham chiếu cũ tại [`examples/motocare_reference/artifacts/`](../../examples/motocare_reference/artifacts/).
