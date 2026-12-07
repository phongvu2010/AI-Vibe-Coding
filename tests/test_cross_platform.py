import ast
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def test_gitattributes_configuration():
    """Kiểm tra cấu hình .gitattributes bảo đảm chuẩn hóa Line Endings (LF)."""
    gitattributes_file = BASE_DIR / ".gitattributes"
    assert (
        gitattributes_file.exists()
    ), "Tập tin .gitattributes không tồn tại ở thư mục gốc!"
    content = gitattributes_file.read_text(encoding="utf-8")
    assert "*.sh text eol=lf" in content
    assert "Dockerfile* text eol=lf" in content
    assert "* text=auto" in content


def test_scripts_file_io_uses_utf8_encoding():
    """Kiểm tra tĩnh AST toàn bộ mã nguồn scripts bảo đảm luôn khai báo encoding='utf-8'."""
    py_files = list((BASE_DIR / "scripts").rglob("*.py"))
    assert len(py_files) > 0

    for py_file in py_files:
        code = py_file.read_text(encoding="utf-8")
        tree = ast.parse(code, filename=str(py_file))
        for node in ast.walk(tree):
            # Kiểm tra write_text
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "write_text"
            ):
                has_enc = any(kw.arg == "encoding" for kw in node.keywords)
                assert (
                    has_enc
                ), f"Phát hiện write_text thiếu encoding tại {py_file.name}:{node.lineno}"

            # Kiểm tra read_text
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "read_text"
            ):
                has_enc = any(kw.arg == "encoding" for kw in node.keywords)
                assert (
                    has_enc
                ), f"Phát hiện read_text thiếu encoding tại {py_file.name}:{node.lineno}"

            # Kiểm tra open() cho text mode
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "open"
            ):
                has_enc = any(kw.arg == "encoding" for kw in node.keywords)
                is_binary = any(
                    isinstance(a, ast.Constant) and "b" in str(a.value)
                    for a in node.args[1:]
                )
                is_binary = is_binary or any(
                    kw.arg == "mode"
                    and isinstance(kw.value, ast.Constant)
                    and "b" in str(kw.value.value)
                    for kw in node.keywords
                )
                if not is_binary:
                    assert (
                        has_enc
                    ), f"Phát hiện open() text mode thiếu encoding='utf-8' tại {py_file.name}:{node.lineno}"


def test_all_file_io_uses_utf8_encoding():
    """Kiểm tra tĩnh AST toàn bộ mã nguồn scripts & src bảo đảm luôn khai báo encoding='utf-8'."""
    py_files = [
        f
        for f in list((BASE_DIR / "scripts").rglob("*.py"))
        + list((BASE_DIR / "src").rglob("*.py"))
        if "__pycache__" not in str(f)
    ]
    assert len(py_files) > 0

    for py_file in py_files:
        code = py_file.read_text(encoding="utf-8")
        tree = ast.parse(code, filename=str(py_file))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "write_text"
            ):
                has_enc = any(kw.arg == "encoding" for kw in node.keywords)
                assert (
                    has_enc
                ), f"Phát hiện write_text thiếu encoding tại {py_file.name}:{node.lineno}"

            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "read_text"
            ):
                has_enc = any(kw.arg == "encoding" for kw in node.keywords)
                assert (
                    has_enc
                ), f"Phát hiện read_text thiếu encoding tại {py_file.name}:{node.lineno}"

            # Kiểm tra open() cho text mode
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "open"
            ):
                has_enc = any(kw.arg == "encoding" for kw in node.keywords)
                is_binary = any(
                    isinstance(a, ast.Constant) and "b" in str(a.value)
                    for a in node.args[1:]
                )
                is_binary = is_binary or any(
                    kw.arg == "mode"
                    and isinstance(kw.value, ast.Constant)
                    and "b" in str(kw.value.value)
                    for kw in node.keywords
                )
                if not is_binary:
                    assert (
                        has_enc
                    ), f"Phát hiện open() text mode thiếu encoding='utf-8' tại {py_file.name}:{node.lineno}"


def test_unified_vibe_cli_cross_platform():
    """Kiểm tra sự hiện diện của Unified CLI vibe.py và tính tương thích đa nền tảng."""
    vibe_py = BASE_DIR / "vibe.py"
    assert vibe_py.exists(), "vibe.py không tồn tại ở thư mục gốc!"
    content = vibe_py.read_text(encoding="utf-8")
    for cmd in ("doctor", "smoke", "contracts", "migrations", "agents"):
        assert cmd in content, f"vibe.py thiếu lệnh {cmd}"


def test_hook_dispatcher_cross_platform():
    """Kiểm tra hook_dispatcher.py thực thi mượt mà trên mọi OS không phụ thuộc sh."""
    from scripts import hook_dispatcher

    # Kiểm tra các actions trả về exit code 0
    assert hook_dispatcher.dispatch_guardrails_reminder() == 0
    assert hook_dispatcher.dispatch_checkpoint_reminder() == 0
    assert hook_dispatcher.dispatch_post_command_audit() == 0
    # post_tool_audit kiểm tra trên repo
    res_code = hook_dispatcher.dispatch_post_tool_audit()
    assert res_code in (0, 1)


def test_git_lock_retry_mechanism():
    """Kiểm tra cơ chế retry an toàn của run_git_with_retry khi gặp index.lock trên Windows."""
    from scripts.verify_ownership import run_git_with_retry

    res = run_git_with_retry(["git", "status", "--porcelain"], BASE_DIR)
    assert res.returncode == 0, f"Git status thất bại: {res.stderr}"


def test_start_dev_offline_resilience():
    """Kiểm tra tính năng chẩn đoán cổng và khả năng phục hồi khi thiếu node_modules của start_dev.py."""
    import subprocess
    import sys

    res = subprocess.run(
        [sys.executable, "scripts/start_dev.py", "--check"],
        cwd=str(BASE_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0
    assert "AI-Vibe-Coding — Local Development Servers" in res.stdout


def test_extract_ts_types_node_ast():
    """Kiểm tra extract_ts_types.cjs phân tích cú pháp TypeScript AST thành công."""
    import json
    import shutil
    import subprocess

    node_bin = shutil.which("node")
    if not node_bin:
        return

    script_path = BASE_DIR / "scripts" / "extract_ts_types.cjs"
    types_path = BASE_DIR / "src" / "frontend" / "src" / "types"
    assert script_path.exists()
    assert types_path.exists()

    res = subprocess.run(
        [node_bin, str(script_path), str(types_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert res.returncode == 0
    data = json.loads(res.stdout)
    assert "interfaces" in data
    assert len(data["interfaces"]) > 0
    if "User" in data["interfaces"]:
        assert "id" in data["interfaces"]["User"]
        assert "email" in data["interfaces"]["User"]
    else:
        assert "BaseEntity" in data["interfaces"]
        assert "id" in data["interfaces"]["BaseEntity"]
        assert "created_at" in data["interfaces"]["BaseEntity"]


def test_openapi_mock_generator():
    """Kiểm tra scripts/generate_mocks.py tự động sinh mock fixtures thành công."""
    import importlib.util

    from scripts.generate_mocks import export_all_mocks

    specs_dir = BASE_DIR / "docs" / "specs"
    has_spec = any(specs_dir.glob("**/openapi.*")) if specs_dir.exists() else False
    if importlib.util.find_spec("fastapi") is None and not has_spec:
        return

    generated = export_all_mocks()
    assert isinstance(generated, list)
    user_mock_file = (
        BASE_DIR / "src" / "frontend" / "src" / "lib" / "api" / "mocks" / "user_mock.ts"
    )
    if user_mock_file.exists():
        content = user_mock_file.read_text(encoding="utf-8")
        assert "mockUsers" in content
        assert "mockPaginatedUsers" in content
        assert "mockWrappedUsers" in content


def test_makefile_uses_cross_platform_commands():
    """Đảm bảo Makefile và make/lifecycle.mk không dùng cú pháp POSIX-only gây lỗi trên Windows CMD/PowerShell."""
    forbidden_patterns = [
        "if [ ",
        "mkdir -p",
        "2>/dev/null",
        "PYTHONPATH=",
        "zip -r",
        "date +%",
    ]
    for rel_path in ("Makefile", "make/lifecycle.mk"):
        content = (BASE_DIR / rel_path).read_text(encoding="utf-8")
        for pat in forbidden_patterns:
            assert pat not in content, (
                f"Phát hiện cú pháp POSIX-only '{pat}' trong {rel_path}"
            )
    makefile_content = (BASE_DIR / "Makefile").read_text(encoding="utf-8")
    assert "scripts/run_tests.cjs" not in makefile_content
    assert "src/frontend/run_tests.cjs" in makefile_content


def test_hooks_json_uses_cross_platform_hook_runner():
    """Đảm bảo .agent/hooks.json không gọi cứng 'python' (gãy trên macOS/Linux) mà dùng hook_runner.cjs."""
    import json
    import shutil
    import subprocess

    hooks_file = BASE_DIR / ".agent" / "hooks.json"
    hooks_data = json.loads(hooks_file.read_text(encoding="utf-8"))
    runner_file = BASE_DIR / "scripts" / "hook_runner.cjs"
    assert runner_file.exists(), "Thiếu scripts/hook_runner.cjs"

    commands = []
    for entry in hooks_data.values():
        for phase in ("PreInvocation", "PostToolUse"):
            for item in entry.get(phase, []):
                if "command" in item:
                    commands.append(item["command"])
                for nested in item.get("hooks", []):
                    if "command" in nested:
                        commands.append(nested["command"])

    assert len(commands) >= 4
    for cmd in commands:
        assert not cmd.startswith("python "), f"Hook vẫn gọi cứng 'python': {cmd}"
        assert "scripts/hook_runner.cjs" in cmd

    if shutil.which("node"):
        res = subprocess.run(
            ["node", str(runner_file), "--action", "post-command-audit"],
            cwd=str(BASE_DIR),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        assert res.returncode == 0
        assert "audit" in res.stdout


def test_clean_skeleton_sync_db_baseline(monkeypatch):
    """Kiểm tra clean_skeleton.sync_db_baseline xử lý skip, offline và orphan revision -> stamp base."""
    import subprocess

    from scripts import clean_skeleton

    assert clean_skeleton.sync_db_baseline(phase="post", skip_db_sync=True) == "skipped"

    calls = []

    def fake_offline(args, python_bin):
        calls.append(args)
        return subprocess.CompletedProcess(
            args=args, returncode=1, stdout="", stderr="ConnectionRefusedError: could not connect"
        )

    monkeypatch.setattr(clean_skeleton, "_run_alembic_cmd", fake_offline)
    assert clean_skeleton.sync_db_baseline(phase="post") == "offline"

    calls.clear()

    def fake_orphan(args, python_bin):
        calls.append(args)
        if args == ["check"]:
            return subprocess.CompletedProcess(
                args=args,
                returncode=1,
                stdout="",
                stderr="FAILED: Can't locate revision identified by '394b11081891'",
            )
        return subprocess.CompletedProcess(args=args, returncode=0, stdout="", stderr="")

    monkeypatch.setattr(clean_skeleton, "_run_alembic_cmd", fake_orphan)
    assert clean_skeleton.sync_db_baseline(phase="post") == "synced"
    assert calls == [["check"], ["stamp", "base"]]
