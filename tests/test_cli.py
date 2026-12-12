"""Smoke tests for the CLI scaffold."""

import pytest

from bbdb.cli import main


def test_no_command_prints_help(capsys: pytest.CaptureFixture[str]) -> None:
    assert main([]) == 0
    assert "usage: bbdb" in capsys.readouterr().out


def test_version_flag(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert "bbdb" in capsys.readouterr().out


def test_placeholder_command(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["qa", "--town", "blackrock"]) == 0
    assert "qa:" in capsys.readouterr().out
