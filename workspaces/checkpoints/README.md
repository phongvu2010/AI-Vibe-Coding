# 💾 CHECKPOINTS DIRECTORY (RUNTIME PERSISTENCE)

Thư mục này lưu trữ các điểm kiểm soát (checkpoints) trạng thái chu trình SDLC State Machine để hỗ trợ tính năng tạm dừng (HITL Quality Gate Pause) và khôi phục phiên làm việc:
```bash
make resume               # hoặc: vibe resume
make checkpoint           # hoặc: vibe checkpoint
```

> 💡 **Gợi ý:** Để xem danh sách các checkpoints hiện tại: `vibe checkpoint list` hoặc `make checkpoints`.
