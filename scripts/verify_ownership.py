#!/usr/bin/env python3
"""
verify_ownership.py — Cưỡng chế Ranh giới Sở hữu Mã nguồn (Deterministic Boundary Enforcement).
Thuộc hệ thống AI-Vibe-Coding (Antigravity 2.0).

Chức năng:
1. Kiểm tra danh sách file thay đổi (qua git diff/status hoặc --files) xem có vi phạm
   ma trận quyền sở hữu (File Partitioning) của từng Subagent hay không.
2. Bảo vệ tuyệt đối các tệp cấu hình gốc (Root Configuration Protection):
   pyproject.toml, docker-compose.yml, alembic.ini, package.json (chỉ tech-lead được sửa).
3. Tích hợp vào Wave Handshake Gate, Smoke Test (--agent / --ownership), và CI/CD.

Cách sử dụng:
    python scripts/verify_ownership.py --agent db-dev
    python scripts/verify_ownership.py --agent backend-dev --files src/backend/app/main.py
    python scripts/verify_ownership.py --check-tree
    python scripts/verify_ownership.py --agent db-dev --json
"""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

# Đảm bảo console UTF-8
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

ROOT_DIR = Path(__file__).resolve().parent.parent

# Tệp cấu hình gốc được bảo vệ tuyệt đối (chỉ tech-lead được sửa)
PROTECTED_ROOT_FILES: set[str] = {
    "pyproject.toml",
    "docker-compose.yml",
    "alembic.ini",
    "src/frontend/package.json",
    "src/mobile/package.json",
    "requirements.txt",
}

# Ma trận phân vùng quyền sở hữu chuẩn hóa (đồng bộ với AGENTS.md & security_guardrails.md)
AGENT_OWNERSHIP_RULES: dict[str, list[str]] = {
    "tech-lead": ["*"],
    "account-lead": ["docs/specs/", "workspaces/artifacts/"],
    "lead-ba": ["docs/specs/", "workspaces/artifacts/"],
    "uiux-designer": ["docs/specs/", "workspaces/artifacts/"],
    "discovery-squad": ["docs/specs/", "workspaces/artifacts/"],
    "system-architect": ["docs/specs/", "workspaces/artifacts/"],
    "security-architect": ["docs/specs/", "workspaces/artifacts/"],
    "tech-planner": ["docs/specs/", "workspaces/artifacts/"],
    "architecture-squad": ["docs/specs/", "workspaces/artifacts/"],
    "db-dev": ["src/db/"],
    "frontend-dev": ["src/frontend/", "src/mobile/"],
    "backend-dev": ["src/backend/"],
    "devops-engineer": [
        "docker-compose.yml",
        "infra/",
        "scripts/",
        "Dockerfile",
        "src/backend/Dockerfile",
        "src/frontend/Dockerfile",
        ".dockerignore",
        ".env.example",
    ],
    "dev-squad": ["src/"],
    "qa-tester": [
        "docs/specs/",
        "tests/",
        "workspaces/artifacts/",
        "src/backend/tests/",
        "src/db/tests/",
        "src/frontend/__tests__/",
    ],
    "code-reviewer": ["docs/specs/", "workspaces/artifacts/"],
    "qa-squad": ["docs/specs/", "tests/", "workspaces/artifacts/"],
    "release-engineer": ["dist/", "scripts/", "docs/specs/", "workspaces/artifacts/"],
    "tech-writer": [
        "docs/specs/",
        "docs/company/",
        "USER_MANUAL.md",
        "API_GUIDE.md",
        "DEPLOYMENT.md",
        "README.md",
    ],
    "handover-lead": ["docs/specs/", "workspaces/artifacts/"],
    "release-squad": ["dist/", "docs/specs/", "docs/company/", "workspaces/artifacts/"],
    "fast-track-squad": ["src/", "tests/", "docs/specs/"],
}

ALIAS_MAP: dict[str, str] = {
    "ba": "lead-ba",
    "planner": "tech-planner",
    "reviewer": "code-reviewer",
    "tester": "qa-tester",
    "db": "db-dev",
    "backend": "backend-dev",
    "frontend": "frontend-dev",
    "devops": "devops-engineer",
}


def normalize_agent_id(agent_id: str) -> str:
    """Chuẩn hóa tên agent về canonical ID."""
    clean = agent_id.strip().lower().lstrip("@")
    return ALIAS_MAP.get(clean, clean)


def _matches_ownership_rule(rel_path: str, rule_pattern: str) -> bool:
    """Check whether a relative path matches a prefix or regex ownership rule."""
    if rule_pattern.startswith("regex:"):
        return bool(re.match(rule_pattern[6:], rel_path))
    return rel_path == rule_pattern or rel_path.startswith(rule_pattern)


def normalize_rel_path(file_path: str, root_dir: Path) -> str:
    """Chuẩn hóa đường dẫn về dạng relative POSIX (/) so với root_dir."""
    p = Path(file_path)
    if p.is_absolute():
        try:
            p = p.relative_to(root_dir.resolve())
        except ValueError:
            pass
    posix = p.as_posix()
    while posix.startswith("./"):
        posix = posix[2:]
    return posix.lstrip("/")


def run_git_with_retry(
    cmd: list[str],
    cwd: Path,
    retries: int = 4,
    initial_delay: float = 0.15,
    backoff_factor: float = 2.0,
    stale_lock_timeout_sec: float = 10.0,
) -> subprocess.CompletedProcess:
    """Thực thi lệnh git an toàn với cơ chế retry khi gặp xung đột file lock (.git/index.lock).

    Giải quyết triệt để tranh chấp lock trên Windows hoặc khi có nhiều Subagent/IDE watcher
    hoạt động đồng thời. Nếu phát hiện file index.lock quá hạn (stale lock > 10s), tự động
    thu hồi an toàn và thực thi lại.
    """
    delay = initial_delay
    last_res: subprocess.CompletedProcess | None = None
    lock_file = cwd / ".git" / "index.lock"

    for attempt in range(1, retries + 1):
        try:
            res = subprocess.run(
                cmd,
                cwd=str(cwd),
                capture_output=True,
                text=True,
                check=False,
            )
            last_res = res
            if res.returncode == 0:
                return res

            err = (res.stderr or "").lower()
            is_lock_error = (
                "index.lock" in err
                or "unable to create" in err
                or "file exists" in err
                or lock_file.exists()
            )

            if is_lock_error:
                if attempt < retries:
                    time.sleep(delay)
                    delay *= backoff_factor
                    continue

                # Lần thử cuối: kiểm tra stale lock nếu lock_file thực sự tồn tại
                if lock_file.exists():
                    try:
                        mtime = lock_file.stat().st_mtime
                        if (time.time() - mtime) > stale_lock_timeout_sec:
                            sys.stderr.write(
                                f"⚠️ [GIT LOCK AUTO-HEAL] Phát hiện stale lock '{lock_file.name}' "
                                f"(tuổi > {stale_lock_timeout_sec}s). Tự động dọn dẹp để phục hồi...\n"
                            )
                            lock_file.unlink(missing_ok=True)
                            return subprocess.run(
                                cmd,
                                cwd=str(cwd),
                                capture_output=True,
                                text=True,
                                check=False,
                            )
                    except Exception:
                        pass
            return res
        except Exception:
            if attempt < retries:
                time.sleep(delay)
                delay *= backoff_factor
            else:
                break

    return (
        last_res
        if last_res is not None
        else subprocess.CompletedProcess(
            cmd, returncode=1, stdout="", stderr="Git execution failed after retries"
        )
    )


def get_git_changed_files(root_dir: Path) -> list[str]:
    """Lấy danh sách các file đang bị sửa đổi hoặc mới thêm trong git working tree."""
    try:
        res = run_git_with_retry(
            ["git", "status", "--porcelain"],
            cwd=root_dir,
        )
        if res.returncode != 0:
            return []
        files: list[str] = []
        for line in res.stdout.splitlines():
            if len(line) < 4:
                continue
            path_part = line[3:].strip()
            if " -> " in path_part:
                path_part = path_part.split(" -> ", 1)[1].strip()
            path_part = path_part.strip('"')
            if path_part:
                files.append(path_part)
        return files
    except Exception:
        return []


def check_files_ownership(
    agent_id: str,
    files: list[str],
    root_dir: Path = ROOT_DIR,
    allow_root_config: bool = False,
    parallel_agents: list[str] | None = None,
    exclude_prefixes: list[str] | None = None,
) -> dict[str, Any]:
    """Kiểm tra danh sách file có nằm trong vùng sở hữu hợp lệ của agent không.

    Hỗ trợ kiểm tra song song Wave 1 (`parallel_agents` / `exclude_prefixes`):
    các file thuộc vùng sở hữu của peer agent đang chạy song song sẽ được bỏ qua
    ở bước Path Boundary (ghi nhận vào `skipped_parallel_files`), nhưng vẫn bị
    kiểm tra chặt ở bước `PROTECTED_ROOT_FILES`.
    """
    canonical = normalize_agent_id(agent_id)
    if canonical not in AGENT_OWNERSHIP_RULES:
        return {
            "passed": False,
            "agent": canonical,
            "checked_files": len(files),
            "skipped_parallel_files": [],
            "violations": [
                {
                    "file": "*",
                    "reason": f"Agent '{agent_id}' không tồn tại trong RACI Ownership Matrix.",
                    "rule": "UNKNOWN_AGENT",
                }
            ],
        }

    allowed_prefixes = AGENT_OWNERSHIP_RULES[canonical]
    parallel_patterns: list[str] = []
    for peer in parallel_agents or []:
        peer_canonical = normalize_agent_id(peer)
        if peer_canonical not in AGENT_OWNERSHIP_RULES:
            return {
                "passed": False,
                "agent": canonical,
                "checked_files": len(files),
                "skipped_parallel_files": [],
                "violations": [
                    {
                        "file": "*",
                        "reason": f"Parallel agent '{peer}' không tồn tại trong RACI Ownership Matrix.",
                        "rule": "UNKNOWN_PARALLEL_AGENT",
                    }
                ],
            }
        for pat in AGENT_OWNERSHIP_RULES[peer_canonical]:
            if pat != "*":
                parallel_patterns.append(pat)

    for raw_prefix in exclude_prefixes or []:
        norm_prefix = normalize_rel_path(raw_prefix, root_dir)
        if norm_prefix:
            parallel_patterns.append(norm_prefix)

    violations: list[dict[str, str]] = []
    skipped_parallel_files: list[str] = []

    for raw_file in files:
        rel = normalize_rel_path(raw_file, root_dir)
        if not rel:
            continue

        # 1. Kiểm tra Root Configuration Protection (luôn áp dụng trước parallel filter)
        if (
            rel in PROTECTED_ROOT_FILES
            and canonical != "tech-lead"
            and not allow_root_config
        ):
            # Ngoại lệ duy nhất: devops-engineer được phép sửa docker-compose.yml khi được chỉ định
            if not (canonical == "devops-engineer" and rel == "docker-compose.yml"):
                violations.append(
                    {
                        "file": rel,
                        "reason": (
                            f"Vi phạm Root Configuration Protection: '{canonical}' không được phép "
                            f"sửa '{rel}'. Hãy cắm cờ [DEPENDENCY REQUIRED] để Tech Lead xử lý."
                        ),
                        "rule": "ROOT_CONFIG_PROTECTION",
                    }
                )
                continue

        # 2. Kiểm tra Path Ownership Whitelist
        if "*" in allowed_prefixes:
            continue

        is_allowed = any(
            _matches_ownership_rule(rel, prefix) for prefix in allowed_prefixes
        )
        if is_allowed:
            continue

        # 3. Bỏ qua các file thuộc peer agent đang chạy song song hợp lệ (vd: Wave 1)
        if parallel_patterns and any(
            _matches_ownership_rule(rel, pat) for pat in parallel_patterns
        ):
            skipped_parallel_files.append(rel)
            continue

        violations.append(
            {
                "file": rel,
                "reason": (
                    f"Vi phạm Path Boundary: '{canonical}' chỉ được phép thao tác trong "
                    f"{allowed_prefixes}, không được sửa '{rel}'."
                ),
                "rule": "PATH_BOUNDARY_VIOLATION",
            }
        )

    return {
        "passed": len(violations) == 0,
        "agent": canonical,
        "allowed_prefixes": allowed_prefixes,
        "checked_files": len(files),
        "skipped_parallel_files": skipped_parallel_files,
        "violations": violations,
    }


def check_workspace_tree(root_dir: Path = ROOT_DIR) -> dict[str, Any]:
    """Kiểm tra tổng thể cấu trúc phân vùng (không có file rác/sai vị trí trong src/)."""
    src_dir = root_dir / "src"
    warnings: list[str] = []
    violations: list[dict[str, str]] = []

    if src_dir.exists():
        allowed_src_subdirs = {"db", "backend", "frontend", "mobile", "__pycache__"}
        for item in src_dir.iterdir():
            if item.name.startswith("."):
                continue
            if item.is_dir() and item.name not in allowed_src_subdirs:
                warnings.append(
                    f"Thư mục lạ trong src/: 'src/{item.name}/' (chuẩn gồm db, backend, frontend, mobile)."
                )
            elif item.is_file() and item.name not in {
                "__init__.py",
                "README.md",
                "AGENTS.md",
            }:
                violations.append(
                    {
                        "file": f"src/{item.name}",
                        "reason": f"File '{item.name}' đặt sai vị trí trực tiếp dưới src/ (phải nằm trong layer con).",
                        "rule": "TREE_PARTITION_VIOLATION",
                    }
                )

    return {
        "passed": len(violations) == 0,
        "warnings": warnings,
        "violations": violations,
    }


# Mẫu nhận diện rò rỉ bí mật trong mã nguồn (đồng bộ với .agent/skills/secret_scanner/SKILL.md)
SECRET_CONTENT_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "Database Connection String",
        re.compile(
            r"(?:postgresql|postgres|mysql|mongodb)\+?[a-z]*://[^:\s]+:[^@\s]+@(?!localhost|127\.0\.0\.1)"
        ),
    ),
    (
        "API Key / Secret Token",
        re.compile(
            r"(?i)(?:api_key|secret_key|jwt_secret|auth_token)\s*=\s*['\"][a-zA-Z0-9_\-\.]{16,}['\"]"
        ),
    ),
    (
        "OpenAI / Anthropic Key",
        re.compile(r"(?:sk-[a-zA-Z0-9]{20,}|sk-ant-[a-zA-Z0-9]{20,})"),
    ),
    ("Google API Key", re.compile(r"AIza[0-9A-Za-z\-_]{35}")),
    ("GitHub Personal Token", re.compile(r"(?:ghp|gho|ghu|ghs|ghr)_[a-zA-Z0-9]{36}")),
    (
        "Private Key / Certificate",
        re.compile(r"-----BEGIN (?:RSA |EC |DSA )?PRIVATE KEY-----"),
    ),
    (
        "Webhook with Credentials",
        re.compile(
            r"https://(?:discord\.com/api/webhooks|hooks\.slack\.com/services)/[a-zA-Z0-9_\-/]+"
        ),
    ),
]

_SECRET_SCAN_EXTENSIONS = {
    ".py",
    ".ts",
    ".tsx",
    ".js",
    ".jsx",
    ".cjs",
    ".mjs",
    ".yaml",
    ".yml",
    ".json",
}
_SECRET_SCAN_IGNORE_PREFIXES = (
    "tests/",
    "docs/",
    "examples/",
    "workspaces/",
    ".agent/",
)
_SECRET_SCAN_IGNORE_NAMES = {
    "verify_ownership.py",
    "package-lock.json",
}


def scan_files_for_secrets(
    files: list[str], root_dir: Path = ROOT_DIR
) -> list[dict[str, str]]:
    """Quét nhanh (<50ms) các file mã nguồn để phát hiện bí mật bị hardcode."""
    violations: list[dict[str, str]] = []
    for raw_file in files:
        rel = normalize_rel_path(raw_file, root_dir)
        if not rel or rel.startswith(_SECRET_SCAN_IGNORE_PREFIXES):
            continue
        p = root_dir / rel
        if not p.is_file() or p.name in _SECRET_SCAN_IGNORE_NAMES:
            continue
        if (
            p.suffix.lower() not in _SECRET_SCAN_EXTENSIONS
            or "/tests/" in rel
            or "/__tests__/" in rel
        ):
            continue
        try:
            content = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for secret_label, pattern in SECRET_CONTENT_PATTERNS:
            if pattern.search(content):
                violations.append(
                    {
                        "file": rel,
                        "reason": f"Phát hiện {secret_label} nghi vấn bị hardcode trong '{rel}'. Hãy chuyển vào biến môi trường (.env).",
                        "rule": "HARDCODED_SECRET_DETECTED",
                    }
                )
                break
    return violations


def _has_stdin_data() -> bool:
    """Kiểm tra phi chặn (non-blocking) xem stdin có dữ liệu hay không."""
    if sys.stdin is None or sys.stdin.isatty():
        return False
    if sys.platform == "win32":
        try:
            import msvcrt
            from ctypes import byref, windll
            from ctypes.wintypes import DWORD, HANDLE

            handle = msvcrt.get_osfhandle(sys.stdin.fileno())
            avail = DWORD()
            if windll.kernel32.PeekNamedPipe(
                HANDLE(handle), None, 0, None, byref(avail), None
            ):
                return avail.value > 0
        except Exception:
            return False
        return False
    else:
        try:
            import select

            r, _, _ = select.select([sys.stdin], [], [], 0)
            return bool(r)
        except Exception:
            return False


def _read_hook_stdin_context() -> dict[str, Any]:
    """Đọc JSON payload tùy chọn từ stdin nếu hook runner truyền metadata (non-TTY, non-blocking)."""
    if not _has_stdin_data():
        return {}
    try:
        raw = sys.stdin.read().strip()
        if not raw:
            return {}
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _get_snapshot_path(root_dir: Path, label: str) -> Path:
    """Resolve deterministic snapshot file path outside tracked source directories."""
    safe_label = re.sub(r"[^a-zA-Z0-9_-]", "_", label.strip()) or "default"
    git_dir = root_dir / ".git"
    if git_dir.is_dir():
        return git_dir / f".vibe_ownership_snapshot_{safe_label}.json"
    dist_dir = root_dir / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    return dist_dir / f".ownership_snapshot_{safe_label}.json"


def compute_workspace_hashes(root_dir: Path) -> dict[str, str]:
    """Compute SHA256 hashes for tracked workspace zones (src, tests, docs/specs, root configs)."""
    ignored_parts = {".git", ".venv", "node_modules", "__pycache__", ".next", "dist"}
    hashes: dict[str, str] = {}

    for zone in ("src", "tests", "docs/specs"):
        zone_dir = root_dir / zone
        if not zone_dir.exists():
            continue
        for p in sorted(zone_dir.rglob("*")):
            if not p.is_file() or any(part in ignored_parts for part in p.parts):
                continue
            rel = normalize_rel_path(str(p), root_dir)
            try:
                hashes[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
            except OSError:
                continue

    for cfg in sorted(PROTECTED_ROOT_FILES):
        cfg_path = root_dir / cfg
        if cfg_path.is_file():
            try:
                hashes[cfg] = hashlib.sha256(cfg_path.read_bytes()).hexdigest()
            except OSError:
                continue

    return hashes


def save_ownership_snapshot(root_dir: Path, label: str) -> tuple[Path, int]:
    """Save current workspace file hashes to a named ownership snapshot."""
    hashes = compute_workspace_hashes(root_dir)
    snap_path = _get_snapshot_path(root_dir, label)
    snap_path.write_text(
        json.dumps({"label": label, "files": hashes}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return snap_path, len(hashes)


def get_snapshot_changed_files(root_dir: Path, label: str) -> list[str]:
    """Return files created, modified, or deleted since the named ownership snapshot."""
    snap_path = _get_snapshot_path(root_dir, label)
    if not snap_path.exists():
        raise FileNotFoundError(
            f"Không tìm thấy ownership snapshot '{label}' tại {snap_path}. "
            f"Hãy chạy --snapshot-take {label} trước."
        )
    data = json.loads(snap_path.read_text(encoding="utf-8"))
    prev_hashes: dict[str, str] = data.get("files", {})
    curr_hashes = compute_workspace_hashes(root_dir)

    changed: set[str] = set()
    for rel, digest in curr_hashes.items():
        if prev_hashes.get(rel) != digest:
            changed.add(rel)
    for rel in prev_hashes:
        if rel not in curr_hashes:
            changed.add(rel)
    return sorted(changed)


def run_hook_guard(
    root_dir: Path = ROOT_DIR, agent_id: str | None = None
) -> dict[str, Any]:
    """Kiểm tra nhanh (<50ms) cho PostToolUse hook: phân vùng src/, ownership và chống lộ bí mật."""
    hook_ctx = _read_hook_stdin_context()
    tree_res = check_workspace_tree(root_dir)
    violations: list[dict[str, str]] = list(tree_res["violations"])

    changed_files = get_git_changed_files(root_dir)
    sensitive_names = {".env", ".env.local", ".env.production", "id_rsa", "id_ed25519"}
    sensitive_exts = {".pem", ".key", ".p12", ".pfx"}

    for raw_file in changed_files:
        rel = normalize_rel_path(raw_file, root_dir)
        name = Path(rel).name
        if name in sensitive_names or (
            Path(rel).suffix.lower() in sensitive_exts and "tests/" not in rel
        ):
            violations.append(
                {
                    "file": rel,
                    "reason": f"Cảnh báo Zero Hardcoded Secrets: phát hiện file nhạy cảm '{rel}' trong git working tree.",
                    "rule": "SENSITIVE_FILE_EXPOSURE",
                }
            )

    # Quét nội dung file thay đổi để phát hiện hardcoded secrets
    violations.extend(scan_files_for_secrets(changed_files, root_dir))

    # Nếu runtime truyền vào agent_id (qua tham số, env, hoặc hook stdin JSON), kiểm tra luôn ranh giới ownership
    active_agent = (
        agent_id
        or os.getenv("ANTIGRAVITY_AGENT_ID")
        or os.getenv("ANTIGRAVITY_SUBAGENT_ID")
        or os.getenv("SUBAGENT_ID")
        or hook_ctx.get("agent_id")
        or hook_ctx.get("subagent_id")
    )
    warnings: list[str] = []
    root_config_touched = [
        normalize_rel_path(f, root_dir)
        for f in changed_files
        if normalize_rel_path(f, root_dir) in PROTECTED_ROOT_FILES
    ]

    if active_agent and changed_files:
        own_res = check_files_ownership(active_agent, changed_files, root_dir=root_dir)
        violations.extend(own_res["violations"])
    elif not active_agent and changed_files:
        if root_config_touched:
            strict_root = os.getenv("HOOK_STRICT_ROOT_GUARD", "").strip().lower() in {
                "1",
                "true",
                "yes",
            }
            if strict_root:
                for cfg_file in root_config_touched:
                    violations.append(
                        {
                            "file": cfg_file,
                            "reason": f"HOOK_STRICT_ROOT_GUARD đang bật: không thể sửa tệp cấu hình gốc '{cfg_file}' khi chưa xác thực ANTIGRAVITY_AGENT_ID=tech-lead.",
                            "rule": "PROTECTED_ROOT_CONFIG_UNATTRIBUTED",
                        }
                    )
            else:
                warnings.append(
                    f"[ROOT-CONFIG-GUARD] Phát hiện chỉnh sửa tệp cấu hình gốc ({', '.join(root_config_touched)}) khi chưa gán ANTIGRAVITY_AGENT_ID. Chỉ Tech Lead được phép sửa các tệp này."
                )

        touches_src = any(
            normalize_rel_path(f, root_dir).startswith("src/") for f in changed_files
        )
        if touches_src and not root_config_touched:
            warnings.append(
                "ANTIGRAVITY_AGENT_ID chưa được gán; hãy chạy verify_ownership.py --agent <id> tại Wave Handshake Gate."
            )
        elif touches_src and root_config_touched:
            warnings.append(
                "ANTIGRAVITY_AGENT_ID chưa được gán; hãy chạy verify_ownership.py --agent <id> tại Wave Handshake Gate."
            )

    return {
        "passed": len(violations) == 0,
        "checked_files": len(changed_files),
        "agent_checked": active_agent or "unattributed",
        "root_config_touched": root_config_touched,
        "warnings": warnings,
        "violations": violations,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="AI-Vibe-Coding — Deterministic Agent Ownership & Boundary Enforcement"
    )
    parser.add_argument(
        "--agent",
        help="ID của Subagent cần kiểm tra biên giới sở hữu (vd: db-dev, backend-dev, frontend-dev)",
    )
    parser.add_argument(
        "--files",
        nargs="*",
        default=None,
        help="Danh sách file cần kiểm tra (nếu bỏ trống sẽ tự đọc từ git status --porcelain)",
    )
    parser.add_argument(
        "--root",
        default=str(ROOT_DIR),
        help="Thư mục gốc dự án (mặc định: repo root)",
    )
    parser.add_argument(
        "--allow-root-config",
        action="store_true",
        help="Cho phép sửa file cấu hình gốc (dành riêng cho Tech Lead)",
    )
    parser.add_argument(
        "--parallel-agents",
        nargs="*",
        default=None,
        help="Danh sách peer agents đang chạy song song hợp lệ (vd: --parallel-agents frontend-dev ở Wave 1)",
    )
    parser.add_argument(
        "--exclude-prefix",
        nargs="*",
        default=None,
        help="Loại trừ thêm các prefix thư mục khi kiểm tra Path Boundary (không miễn trừ PROTECTED_ROOT_FILES)",
    )
    parser.add_argument(
        "--check-tree",
        action="store_true",
        help="Kiểm tra tính sạch sẽ và phân vùng của cây thư mục src/",
    )
    parser.add_argument(
        "--hook-guard",
        action="store_true",
        help="Chế độ kiểm tra siêu nhanh (<50ms) cho PostToolUse hook",
    )
    parser.add_argument(
        "--scan-secrets",
        action="store_true",
        help="Quét toàn bộ thư mục src/ để phát hiện bí mật bị hardcode",
    )
    parser.add_argument(
        "--snapshot-take",
        metavar="LABEL",
        help="Chụp snapshot SHA256 các file trước khi chạy subagent (Wave 1 attribution)",
    )
    parser.add_argument(
        "--snapshot-diff",
        metavar="LABEL",
        help="Chỉ kiểm tra các file có SHA256 thay đổi so với snapshot LABEL",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Xuất kết quả định dạng JSON",
    )
    args = parser.parse_args()
    root_dir = Path(args.root).resolve()

    if args.snapshot_take:
        snap_path, file_count = save_ownership_snapshot(root_dir, args.snapshot_take)
        if args.json:
            print(
                json.dumps(
                    {
                        "status": "ok",
                        "label": args.snapshot_take,
                        "snapshot_path": str(snap_path),
                        "tracked_files": file_count,
                    },
                    ensure_ascii=False,
                )
            )
        else:
            print(
                f"📸 [OWNERSHIP SNAPSHOT] Đã chụp {file_count} tệp cho '{args.snapshot_take}' -> {snap_path}"
            )
        sys.exit(0)

    if args.hook_guard:
        guard_res = run_hook_guard(root_dir, agent_id=args.agent)
        if guard_res["passed"]:
            payload: dict[str, Any] = {
                "status": "ok",
                "checked_files": guard_res["checked_files"],
                "agent_checked": guard_res.get("agent_checked", "unattributed"),
            }
            if guard_res.get("root_config_touched"):
                payload["root_config_touched"] = guard_res["root_config_touched"]
                payload["injectSteps"] = [
                    {
                        "ephemeralMessage": f"[ROOT-CONFIG-GUARD] Đã chạm tệp cấu hình gốc: {', '.join(guard_res['root_config_touched'])}. Xác nhận chỉ Tech Lead thực hiện thay đổi này."
                    }
                ]
            if guard_res.get("warnings"):
                payload["warnings"] = guard_res["warnings"]
            print(json.dumps(payload, ensure_ascii=False))
            sys.exit(0)
        msg = "; ".join(
            f"[{v['rule']}] {v['file']}: {v['reason']}" for v in guard_res["violations"]
        )
        print(
            json.dumps(
                {
                    "injectSteps": [
                        {"ephemeralMessage": f"[OWNERSHIP/SECRET GUARD ALERT] {msg}"}
                    ]
                }
            )
        )
        sys.exit(1)

    if args.check_tree and not args.agent:
        tree_res = check_workspace_tree(root_dir)
        if args.scan_secrets and (root_dir / "src").exists():
            src_files = [
                str(p.relative_to(root_dir))
                for p in (root_dir / "src").rglob("*")
                if p.is_file()
                and "node_modules" not in p.parts
                and ".venv" not in p.parts
            ]
            secret_violations = scan_files_for_secrets(src_files, root_dir)
            tree_res["violations"].extend(secret_violations)
            tree_res["passed"] = len(tree_res["violations"]) == 0
        if args.json:
            print(json.dumps(tree_res, ensure_ascii=False, indent=2))
        else:
            print(
                "========================================================================"
            )
            print("🛡️ [OWNERSHIP GUARD] Kiểm tra phân vùng cây thư mục src/...")
            print(
                "========================================================================"
            )
            for w in tree_res["warnings"]:
                print(f"   ⚠️ {w}")
            for v in tree_res["violations"]:
                print(f"   ❌ [{v['rule']}] {v['file']}: {v['reason']}")
            if tree_res["passed"]:
                print(
                    "✅ [TREE PARTITION PASSED] Cấu trúc phân vùng src/ đạt chuẩn 100%."
                )
            else:
                print("❌ [TREE PARTITION FAILED] Phát hiện vi phạm phân vùng thư mục.")
        sys.exit(0 if tree_res["passed"] else 1)

    if not args.agent:
        parser.error("Vui lòng cung cấp --agent <agent-id> hoặc --check-tree.")

    if args.files is not None:
        target_files = args.files
    elif args.snapshot_diff:
        try:
            target_files = get_snapshot_changed_files(root_dir, args.snapshot_diff)
        except FileNotFoundError as exc:
            print(f"❌ [OWNERSHIP SNAPSHOT ERROR] {exc}")
            sys.exit(2)
    else:
        target_files = get_git_changed_files(root_dir)
    result = check_files_ownership(
        agent_id=args.agent,
        files=target_files,
        root_dir=root_dir,
        allow_root_config=args.allow_root_config,
        parallel_agents=args.parallel_agents,
        exclude_prefixes=args.exclude_prefix,
    )

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(
            "========================================================================"
        )
        print(f"🛡️ [OWNERSHIP GUARD] Kiểm tra biên giới cho agent '{result['agent']}'")
        print(f"   • Số tệp kiểm tra: {result['checked_files']}")
        if result.get("skipped_parallel_files"):
            print(
                f"   • Bỏ qua {len(result['skipped_parallel_files'])} tệp của peer agent chạy song song"
            )
        print(
            "========================================================================"
        )
        if result["passed"]:
            print(
                f"✅ [BOUNDARY PASSED] Toàn bộ {result['checked_files']} tệp đều nằm trong phân vùng hợp lệ của '{result['agent']}'."
            )
        else:
            for v in result["violations"]:
                print(f"   ❌ [{v['rule']}] {v['file']}: {v['reason']}")
            print(
                f"❌ [BOUNDARY FAILED] Phát hiện {len(result['violations'])} vi phạm ranh giới sở hữu!"
            )

    sys.exit(0 if result["passed"] else 1)


if __name__ == "__main__":
    main()
