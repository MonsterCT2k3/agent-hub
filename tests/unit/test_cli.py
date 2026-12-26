import re
from importlib.metadata import version

import pytest

from agenthub.cli import main


def test_version_uses_installed_package_metadata(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])

    assert exit_info.value.code == 0
    output = capsys.readouterr()
    assert output.out == f"agenthub {version('agenthub')}\n"
    assert output.err == ""


@pytest.mark.parametrize("arguments", [[], ["-h"], ["--help"]])
def test_help_lists_available_options(
    arguments: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    if arguments:
        with pytest.raises(SystemExit) as exit_info:
            main(arguments)
        assert exit_info.value.code == 0
    else:
        assert main(arguments) == 0

    output = capsys.readouterr()
    assert re.search(r"^usage: agenthub\b", output.out)
    assert "--help" in output.out
    assert "--version" in output.out
    assert output.err == ""


def test_unknown_argument_exits_with_usage_error(
    capsys: pytest.CaptureFixture[str],
) -> None:
    with pytest.raises(SystemExit) as exit_info:
        main(["--unknown"])

    assert exit_info.value.code == 2
    output = capsys.readouterr()
    assert output.out == ""
    assert "--unknown" in output.err
