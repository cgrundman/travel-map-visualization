import subprocess
from pathlib import Path

import pytest
from main import parse_args
from utils.output_cleanup import clean_outputs, plan_cleanup


def make(root, name):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"abc")
    return path


def test_cleanup_preserves_tracked_and_custom_outputs(tmp_path, capsys):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    obsolete = make(tmp_path, "plots/test_annual.png")
    protected = make(tmp_path, "gifs/de_1.gif")
    current = make(tmp_path, "plots/optimized_de.png")
    curated = make(tmp_path, "docs/examples/de.webp")
    subprocess.run(["git", "-C", str(tmp_path), "add", "gifs/de_1.gif"], check=True)
    items = clean_outputs(tmp_path)
    assert [item.path for item in items] == [Path("plots/test_annual.png")]
    assert obsolete.exists() and "DRY RUN" in capsys.readouterr().out
    clean_outputs(tmp_path, delete=True)
    assert not obsolete.exists()
    assert protected.exists() and current.exists() and curated.exists()


def test_cleanup_rejects_symlink_directories_and_files(tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    make(outside, "test_annual.png")
    (tmp_path / "plots").symlink_to(outside, target_is_directory=True)
    preview = make(tmp_path, "previews/current.png")
    (tmp_path / "previews/grid_de.png").symlink_to(preview)
    (tmp_path / "previews/escape").symlink_to(outside, target_is_directory=True)
    assert plan_cleanup(tmp_path, protected=set()) == []
    assert [i.path for i in plan_cleanup(tmp_path, "previews", set())] == [Path("previews/current.png")]


def test_preview_scope_and_duplicate_trip(tmp_path):
    make(tmp_path, "previews/calibration/de_2025/comparison.csv")
    make(tmp_path, "previews/calibration/de_2025/h4_r70.png")
    make(tmp_path, "previews/notes.txt")
    make(tmp_path, "plots/Harz_Elbe.png")
    assert not plan_cleanup(tmp_path, protected=set())
    make(tmp_path, "plots/harz_elbe.png")
    assert [i.path for i in plan_cleanup(tmp_path, protected=set())] == [Path("plots/Harz_Elbe.png")]
    assert len(plan_cleanup(tmp_path, "previews", set())) == 2


@pytest.mark.parametrize("argv", [["--delete-outputs"], ["--cleanup-scope", "previews"],
                                 ["--clean-outputs", "--stats"], ["--clean-outputs", "-m", "eu"]])
def test_cleanup_invalid_arguments(argv):
    with pytest.raises(SystemExit):
        parse_args(argv)


def test_cleanup_valid_arguments():
    assert parse_args(["--clean-outputs"]).clean_outputs
    assert parse_args(["--clean-outputs", "--delete-outputs"]).delete_outputs
