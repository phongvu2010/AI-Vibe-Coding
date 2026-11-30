---
name: release_packager
description: "Instructions for Release Engineer and Handover Lead to bundle software packages, compute SHA256 hashes, generate RELEASE_MANIFEST.json, and prepare UAT checklists."
---

# Automated Release Packaging & Handover Skill

Kỹ năng này hướng dẫn `release-engineer` và `handover-lead` thực hiện khâu đóng gói và bàn giao phần mềm:

## 1. Quy Trình Đóng Gói Bản Phát Hành
1. Chạy lệnh:
   ```bash
   python scripts/bundle_release.py <feature-slug> <version>
   ```
2. Kiểm tra các tệp đầu ra trong `dist/releases/`:
   - Gói nén: `<feature-slug>_v<version>_<timestamp>.zip`
   - Bảng kê tệp: `RELEASE_MANIFEST.json` chứa danh sách tệp, kích thước, và mã băm SHA256.

## 2. Chuẩn Bị Hồ Sơ Bàn Giao Khách Hàng (Handover & Acceptance)
Bao gồm 3 tài liệu thiết yếu:
1. `USER_MANUAL.md`: Hướng dẫn cho người dùng cuối trải nghiệm tính năng mới.
2. `UAT_CHECKLIST.md`: Bảng kiểm nghiệm thu chi tiết từng bước cho khách hàng ký duyệt.
3. `DEPLOYMENT.md`: Hướng dẫn vận hành hệ thống bằng Docker.

### 2.1. Cấu Trúc Bảng Kiểm Nghiệm Thu Chuẩn (UAT Checklist Template)
```markdown
# BẢNG KIỂM NGHIỆM THU NGƯỜI DÙNG CUỐI (UAT CHECKLIST)
- Dự án: [Tên dự án] | Phiên bản: v[Version] | Ngày: YYYY-MM-DD

| Mã UAT | Màn Hình / Chức Năng | Các Bước Thao Tác (Step-by-Step) | Kết Quả Mong Đợi | Trạng Thái |
| :---: | :--- | :--- | :--- | :---: |
| **UAT-01** | Đăng ký & Dashboard | 1. Nhập thông tin hợp lệ -> Bấm Đăng ký | Chuyển hướng Dashboard, hiển thị tên | [ ] Đạt |
| **UAT-02** | Xử lý Dữ liệu Sai | 1. Bỏ trống trường bắt buộc -> Bấm Submit | Báo lỗi thân thiện, không treo trang | [ ] Đạt |
| **UAT-03** | Trạng thái Rỗng | 1. Vào danh sách khi chưa có dữ liệu | Hiển thị Empty State kèm nút hành động | [ ] Đạt |
```
