"""The raw history fetch moved to ~/Developer/tempstock/data/fetch; the repo CLI no longer offers it."""

import pytest

from weather_signal import cli


@pytest.mark.parametrize("argv", [["backfill", "--plan"], ["backfill", "--send"], ["history"]])
def test_the_local_raw_fetch_commands_are_gone(argv, capsys):
    with pytest.raises(SystemExit) as got:
        cli.parser().parse_args(argv)
    assert got.value.code == 2 and "invalid choice" in capsys.readouterr().err


def test_the_platform_commands_remain():
    ap = cli.parser()
    assert ap.parse_args(["guard", "status"]).fn is cli.cmd_guard_status
    assert ap.parse_args(["ui-export", "--out", "x"]).fn is cli.cmd_ui_export
