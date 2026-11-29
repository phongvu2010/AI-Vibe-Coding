#!/usr/bin/env python3
"""Backward-compatible wrapper for `scripts/generate_offline_migration.py` (SSOT).

Canonical CLI:
    python3 scripts/generate_offline_migration.py <slug_name>
"""

import sys
from pathlib import Path

_ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent
_SCRIPTS_DIR = _ROOT_DIR / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from generate_offline_migration import (  # noqa: E402
    create_migration,
    find_current_head,
    main,
)

__all__ = ["create_migration", "find_current_head", "main"]

if __name__ == "__main__":
    main()
