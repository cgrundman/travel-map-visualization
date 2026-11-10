import datetime
from argparse import Namespace
from pathlib import Path

import pytest

from utils.output_paths import build_output_path


@pytest.fixture
def args():
    return Namespace(
        map="de",
        scale=2,
        date=None,
        year=None,
        start_date=None,
        end_date=None,
        name=None,
        output_dir=None,
    )


def test_default_png(args):
    assert build_output_path(args, "png") == (
        Path("plots/de_2.png")
    )


def test_default_mp4(args):
    assert build_output_path(args, "mp4") == (
        Path("videos/de_2.mp4")
    )


def test_custom_directory(args):
    args.output_dir = Path("exports")

    assert build_output_path(args, "png") == (
        Path("exports/de_2.png")
    )


def test_custom_name(args):
    args.name = "Germany"

    assert build_output_path(args, "png") == (
        Path("plots/Germany.png")
    )


def test_historical_map(args):
    args.date = datetime.date(2025, 12, 31)

    assert build_output_path(args, "png") == (
        Path("plots/de_2_2025-12-31.png")
    )


def test_annual_map(args):
    args.year = 2026

    assert build_output_path(args, "png") == (
        Path("plots/de_2_annual_2026.png")
    )


def test_invalid_extension(args):
    with pytest.raises(ValueError):
        build_output_path(args, "pdf")


def test_trip_map(args):
    args.start_date = datetime.date(2026, 11, 21)
    args.end_date = datetime.date(2026, 11, 22)
    assert build_output_path(args, "png") == Path(
        "plots/de_2_2026-11-21_to_2026-11-22.png"
    )
