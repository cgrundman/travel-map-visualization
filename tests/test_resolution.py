from pathlib import Path

import pytest

from main import parse_args
from utils.output_paths import build_output_path


@pytest.mark.parametrize("argv, png_scale, video_scale", [
    ([], 3, 1), (["-o", "mp4"], 1, 1), (["-o", "both"], 3, 1),
    (["-o", "both", "-s", "5"], 5, 5),
    (["--preview"], 1, 1),
])
def test_output_resolution(argv, png_scale, video_scale):
    args = parse_args(argv)
    assert args.scale == png_scale
    assert args.video_scale == video_scale


def test_preview_path():
    args = parse_args(["-m", "de", "--preview"])
    assert build_output_path(args, "png") == Path("previews/de_1.png")


def test_preview_custom_directory(tmp_path):
    args = parse_args(["--preview", "--output-dir", str(tmp_path), "--name", "test"])
    assert build_output_path(args, "png") == tmp_path / "test.png"


def test_named_trip_preview(monkeypatch, tmp_path):
    (tmp_path / "trips.json").write_text(
        '{"sample":{"title":"Sample","map":"de","start":"2026-01-01",'
        '"end":"2026-01-02","scale":5}}'
    )
    monkeypatch.chdir(tmp_path)
    args = parse_args(["--trip", "sample", "--preview"])
    assert args.scale == 1
    assert build_output_path(args, "png") == Path("previews/sample.png")


@pytest.mark.parametrize("argv", [
    ["--preview", "-s", "3"], ["--preview", "-o", "both"],
    ["--preview", "--stats"], ["--preview", "--list-trips"],
])
def test_preview_conflicts(argv):
    with pytest.raises(SystemExit):
        parse_args(argv)


def test_render_profile_arguments():
    assert parse_args(["-m", "eu", "--preview", "--profile-render"]).profile_render
    with pytest.raises(SystemExit):
        parse_args(["--profile-render", "--stats"])
