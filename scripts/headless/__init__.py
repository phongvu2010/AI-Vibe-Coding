"""Headless SDLC Orchestrator & App Factory modules (secondary/CI-CD plane per ADR-001)."""

import sys
from pathlib import Path

HEADLESS_DIR = Path(__file__).resolve().parent
SCRIPTS_DIR = HEADLESS_DIR.parent
ROOT_DIR = SCRIPTS_DIR.parent

for _p in (str(HEADLESS_DIR), str(SCRIPTS_DIR), str(ROOT_DIR)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
