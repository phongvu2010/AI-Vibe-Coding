"""Network, Port Alignment & CORS Diagnostic Utility (`scripts/verify_network.py`).

Tích hợp trực tiếp với bộ chẩn đoán doctor.py (`doctor.py --network`).
Verifies connectivity and configuration across the 3 core layers:
1. Backend API (FastAPI port 8000: /health & /api/v1/health)
2. Frontend App (Next.js port 3000 / 3001)
3. Database (PostgreSQL / Supabase port 5432 / 6543)
4. CORS headers validation
"""

import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

# Ensure UTF-8 console output on Windows
if (
    hasattr(sys.stdout, "reconfigure")
    and sys.stdout.encoding
    and sys.stdout.encoding.lower() != "utf-8"
):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if (
    hasattr(sys.stderr, "reconfigure")
    and sys.stderr.encoding
    and sys.stderr.encoding.lower() != "utf-8"
):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

from doctor import run_network_diagnostics


def main() -> int:
    return run_network_diagnostics(ROOT_DIR)


if __name__ == "__main__":
    sys.exit(main())
