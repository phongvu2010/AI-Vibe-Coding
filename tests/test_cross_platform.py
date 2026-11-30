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

