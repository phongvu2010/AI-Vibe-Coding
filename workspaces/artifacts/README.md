# 📂 ARTIFACTS DIRECTORY (EPHEMERAL & TOOL REPORTS)

> **Canonical Artifact Location (SSOT):** Trong quy trình **Antigravity 2.0 Native Orchestration**, toàn bộ tài liệu thiết kế, đặc tả và báo cáo kiểm định (`prd.md`, `plan.md`, `test-report.md`, `test_summary.json`, `review-report.md`, `uat_checklist.md`) được lưu tập trung tại **`docs/specs/<feature-slug>/`** (xem [ADR-001](../../docs/company/ADR-001-control-plane-and-artifacts.md)).

Thư mục `workspaces/artifacts/` chỉ được sử dụng cho:
- **Báo cáo tạm thời sinh bởi công cụ**, ví dụ `04_quality/htmlcov/` từ `make cov-html`.
- **Báo cáo trung gian ngoại tuyến** của các kịch bản kiểm định cục bộ.

> 💡 **Gợi ý:** Tham khảo cấu trúc và tài liệu hướng dẫn mẫu tại [`docs/specs/`](../../docs/specs/) và [`templates/specs/`](../../templates/specs/).
