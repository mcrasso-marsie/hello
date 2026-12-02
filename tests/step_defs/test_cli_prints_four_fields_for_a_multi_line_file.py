"""Step definitions for the 'CLI prints four fields for a multi-line file' scenario (SPEC-0006)."""

from dataclasses import dataclass
from pathlib import Path

import pytest
from pytest_bdd import given, scenario, then, when

from hello.cli import main


@dataclass(frozen=True)
class Outcome:
    status: int
    stdout: str
    stderr: str


@scenario(
    "../features/cli-prints-four-fields-for-a-multi-line-file.feature",
    "CLI prints four fields for a multi-line file",
)
def test_cli_prints_four_fields_for_a_multi_line_file() -> None:
    """Run the scenario end to end."""


@given(
    "a UTF-8 file containing 'one two\\nthree four five\\nsix\\n'",
    target_fixture="path",
)
def write_file(tmp_path: Path) -> Path:
    path = tmp_path / "notes.txt"
    path.write_bytes(b"one two\nthree four five\nsix\n")
    return path


@when("wordcount is run with the path of that file", target_fixture="outcome")
def run_wordcount(path: Path, capsys: pytest.CaptureFixture[str]) -> Outcome:
    status = main([str(path)])
    captured = capsys.readouterr()
    return Outcome(status=status, stdout=captured.out, stderr=captured.err)


@then(
    "stdout is exactly 'words: 6 characters: 22 lines: 3 longest_line_words: 3' "
    "followed by a newline"
)
def check_stdout(outcome: Outcome) -> None:
    assert outcome.stdout == (
        "words: 6 characters: 22 lines: 3 longest_line_words: 3\n"
    )


@then("stderr is empty")
def check_stderr_empty(outcome: Outcome) -> None:
    assert outcome.stderr == ""


@then("the exit status is 0")
def check_exit_status(outcome: Outcome) -> None:
    assert outcome.status == 0
