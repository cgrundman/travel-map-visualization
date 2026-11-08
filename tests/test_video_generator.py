import shutil
from pathlib import Path
from unittest.mock import patch

import pytest
from PIL import Image

from plotting.video_generator import VideoGenerator


def test_empty_frames(tmp_path):
    with pytest.raises(ValueError, match="No PNG"):
        VideoGenerator(tmp_path, tmp_path / "out.mp4").create_video()


def test_nonconsecutive_frames(tmp_path):
    Image.new("RGB", (11, 13)).save(tmp_path / "000001.png")
    with pytest.raises(ValueError, match="consecutively"):
        VideoGenerator(tmp_path, tmp_path / "out.mp4").create_video()


def test_missing_ffmpeg(tmp_path):
    Image.new("RGB", (11, 13)).save(tmp_path / "000000.png")
    with patch("plotting.video_generator.shutil.which", return_value=None):
        with pytest.raises(RuntimeError, match="FFmpeg"):
            VideoGenerator(tmp_path, tmp_path / "out.mp4").create_video()


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg unavailable")
def test_encode_mp4(tmp_path):
    for i, color in enumerate(("red", "green", "blue")):
        Image.new("RGB", (11, 13), color).save(tmp_path / f"{i:06d}.png")
    target = tmp_path / "out.mp4"
    VideoGenerator(tmp_path, target).create_video()
    assert target.is_file()
    assert b"ftyp" in target.read_bytes()[:32]
