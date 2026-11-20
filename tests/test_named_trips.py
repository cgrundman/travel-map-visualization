import datetime
import json
from pathlib import Path

import pytest

from data.trips_loader import get_trip, load_trips
from main import parse_args
from utils.output_paths import build_output_path


ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def config():
    return {
        "title": "Test weekend",
        "map": "de",
        "start": "2026-11-21",
        "end": "2026-11-22",
    }


@pytest.fixture
def trip_file(tmp_path, config):
    path = tmp_path / "trips.json"
    path.write_text(json.dumps({"weekend": config}), encoding="utf-8")
    return path


def test_named_trip_defaults(trip_file):
    args = parse_args(["--trip", "weekend", "--trip-file", str(trip_file)])
    assert args.map == "de"
    assert args.title == "Test weekend"
    assert args.start_date == datetime.date(2026, 11, 21)
    assert args.end_date == datetime.date(2026, 11, 22)
    assert args.scale == 3
    assert args.color_mode == "binary"
    assert args.name == "weekend"
    assert build_output_path(args, "png") == Path("plots/weekend.png")


def test_saved_trip_and_cli_overrides(trip_file, config, tmp_path):
    config.update(scale=4, color_mode="progressive")
    trip_file.write_text(json.dumps({"weekend": config}), encoding="utf-8")
    base = ["--trip", "weekend", "--trip-file", str(trip_file)]
    args = parse_args(base)
    assert (args.scale, args.color_mode) == (4, "progressive")
    args = parse_args(base + [
        "-m", "eu", "-s", "1", "--color-mode", "full",
        "--title", "European view", "--name", "preview",
        "--output-dir", str(tmp_path),
    ])
    assert (args.map, args.scale, args.color_mode) == ("eu", 1, "full")
    assert args.title == "European view"
    assert build_output_path(args, "png") == tmp_path / "preview.png"
    assert get_trip("weekend", trip_file).scale == 4


def test_named_trip_default_catalog(monkeypatch, trip_file):
    monkeypatch.chdir(trip_file.parent)
    args = parse_args(["--trip", "weekend"])
    assert args.title == "Test weekend"
    assert args.map == "de"
    assert args.start_date == datetime.date(2026, 11, 21)
    assert args.end_date == datetime.date(2026, 11, 22)


def test_repository_trip_catalog_is_valid():
    load_trips(ROOT / "trips.json")


def test_legacy_defaults():
    args = parse_args([])
    assert (args.map, args.scale, args.color_mode, args.name) == ("eu", 3, None, None)


@pytest.mark.parametrize("extra", [
    ["--from", "2026-11-21"],
    ["--to", "2026-11-22"],
    ["--date", "2026-11-22"],
    ["--year", "2026"],
    ["--years", "2025", "2026"],
    ["-o", "mp4"],
    ["--stats"],
    ["--annual"],
    ["--monthly"],
    ["--remaining"],
    ["--name", ""],
    ["--title", ""],
])
def test_trip_cli_conflicts(trip_file, extra):
    with pytest.raises(SystemExit):
        parse_args(["--trip", "weekend", "--trip-file", str(trip_file), *extra])


def test_unknown_trip(trip_file, capsys):
    with pytest.raises(SystemExit):
        parse_args(["--trip", "unknown", "--trip-file", str(trip_file)])
    assert "Available trips: weekend" in capsys.readouterr().err


def test_trip_file_requires_trip(trip_file):
    with pytest.raises(SystemExit):
        parse_args(["--trip-file", str(trip_file)])


@pytest.mark.parametrize("field, value", [
    ("title", ""),
    ("title", 5),
    ("map", "xx"),
    ("start", "20261121"),
    ("start", "2026-02-30"),
    ("start", "2026-11-23"),
    ("start", "1677-01-01"),
    ("end", "2262-01-01"),
    ("scale", True),
    ("scale", 6),
    ("color_mode", "wrong"),
    ("unknown", 1),
])
def test_invalid_trip_config(trip_file, config, field, value):
    config[field] = value
    trip_file.write_text(json.dumps({"weekend": config}), encoding="utf-8")
    with pytest.raises(ValueError, match="Trip 'weekend'"):
        load_trips(trip_file)


@pytest.mark.parametrize("content", [
    "[]", "{broken", '{"weekend": {}, "weekend": {}}', '{"../weekend": {}}',
    '{"weekend": {"title": "Missing fields"}}',
    '{"weekend": {"title": "A", "title": "B"}}',
])
def test_invalid_catalog(tmp_path, content):
    path = tmp_path / "trips.json"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        load_trips(path)


def test_missing_catalog(tmp_path):
    with pytest.raises(ValueError, match="Cannot load trip file"):
        load_trips(tmp_path / "missing.json")
