import pytest

from main import parse_args
from plotting.destinations import resolve_label_mode


def test_label_defaults():
    assert resolve_label_mode() == "none"
    assert resolve_label_mode(annual=True) == "period"
    assert resolve_label_mode(animation=True) == "active"


def test_explicit_mode():
    assert resolve_label_mode("none", annual=True) == "none"
    assert parse_args(["--date", "2026-01-01", "--labels", "active"]).labels == "active"
    assert parse_args(["--year", "2026", "--labels", "period"]).labels == "period"


@pytest.mark.parametrize("args", [
    ["--labels", "period"], ["--stats", "--labels", "all"],
    ["--labels", "invalid"],
])
def test_label_conflicts(args):
    with pytest.raises(SystemExit):
        parse_args(args)
