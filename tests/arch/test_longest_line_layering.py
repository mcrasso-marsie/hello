"""Architecture guardrail: hello.longest_line reuses the word rule and the terminator set
and performs no I/O (SPEC-0006).
"""

import ast
import sys
from pathlib import Path

from tests.arch.test_layering import (
    _imported_module_names,
    _referenced_names,
    _sys_stream_attributes,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
LONGEST_LINE_SOURCE = REPO_ROOT / "src" / "hello" / "longest_line.py"
ALLOWED_LONGEST_LINE_IMPORTS = frozenset({"hello.counter", "hello.lines"})
FORBIDDEN_LONGEST_LINE_NAMES = frozenset(
    {"open", "print", "input", "os", "pathlib", "subprocess"}
)
FORBIDDEN_SYS_STREAMS = frozenset({"stdin", "stdout", "stderr"})


def _parse_longest_line() -> ast.Module:
    return ast.parse(LONGEST_LINE_SOURCE.read_text(encoding="utf-8"))


def _from_imports(tree: ast.Module) -> set[tuple[str | None, str]]:
    return {
        (node.module, alias.name)
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
    }


def _defined_functions(tree: ast.Module) -> set[str]:
    return {node.name for node in tree.body if isinstance(node, ast.FunctionDef)}


def _assigned_names(tree: ast.Module) -> set[str]:
    return {
        target.id
        for node in tree.body
        if isinstance(node, ast.Assign)
        for target in node.targets
        if isinstance(target, ast.Name)
    }


def _non_stdlib_imports(tree: ast.Module) -> set[str]:
    imported = {
        name for node in ast.walk(tree) for name in _imported_module_names(node)
    }
    return {
        name for name in imported if name.split(".")[0] not in sys.stdlib_module_names
    }


def test_longest_line_reuses_word_and_terminator_definitions() -> None:
    """hello.longest_line imports the word rule and the terminator set rather than redefining them."""
    tree = _parse_longest_line()
    from_imports = _from_imports(tree)

    assert ("hello.counter", "count_words") in from_imports
    assert ("hello.lines", "LINE_TERMINATORS") in from_imports
    assert "count_words" not in _defined_functions(tree), (
        "longest_line.py must not redefine the word rule"
    )
    assert "LINE_TERMINATORS" not in _assigned_names(tree), (
        "longest_line.py must not redefine the terminators"
    )


def test_longest_line_performs_no_io() -> None:
    """hello.longest_line imports only the standard library, hello.counter and hello.lines."""
    tree = _parse_longest_line()

    assert _non_stdlib_imports(tree) <= ALLOWED_LONGEST_LINE_IMPORTS, (
        "unexpected imports"
    )
    assert not _referenced_names(tree) & FORBIDDEN_LONGEST_LINE_NAMES, (
        "longest_line.py must not reference I/O names"
    )
    assert not _sys_stream_attributes(tree) & FORBIDDEN_SYS_STREAMS, (
        "longest_line.py must not reference sys.stdin, sys.stdout or sys.stderr"
    )
