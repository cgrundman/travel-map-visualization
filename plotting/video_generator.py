"""Encode numbered map PNG frames as an H.264 MP4."""

import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory


def require_ffmpeg():
    executable = shutil.which("ffmpeg")
    if executable is None:
        raise RuntimeError(
            "FFmpeg is required for MP4 output. Install it with "
            "'sudo apt install ffmpeg'."
        )
    return executable


class VideoGenerator:
    def __init__(self, input_folder, output_video, duration=200, fps=None, quality=18):
        self.input_folder = Path(input_folder)
        self.output_video = Path(output_video)
        self.duration = duration
        self.fps = fps
        self.quality = quality

    def create_video(self):
        frames = sorted(self.input_folder.glob("*.png"))
        if not frames:
            raise ValueError("No PNG frames found.")
        expected = [f"{i:06d}.png" for i in range(len(frames))]
        if [p.name for p in frames] != expected:
            raise ValueError("Frames must be consecutively numbered from 000000.")
        if self.duration < 10:
            raise ValueError("Frame duration must be at least 10 ms.")

        if self.fps is not None and (
            not 1 <= self.fps <= 120 or self.fps * self.duration < 1000
        ):
            raise ValueError("FPS must be 1–120 and preserve every visit frame.")
        if not 0 <= self.quality <= 51:
            raise ValueError("Quality must be between 0 and 51.")

        executable = require_ffmpeg()
        self.output_video.parent.mkdir(parents=True, exist_ok=True)

        # Keep the existing five-frame hold at both ends.
        filters = (
            "tpad=start=4:stop=4:start_mode=clone:stop_mode=clone,"
            "pad=ceil(iw/2)*2:ceil(ih/2)*2"
        )

        # Encode beside the destination, replacing it only on success.
        with TemporaryDirectory(dir=self.output_video.parent) as temp_dir:
            target = Path(temp_dir) / "animation.mp4"
            subprocess.run(
                [
                    executable, "-hide_banner", "-loglevel", "error", "-nostdin",
                    "-framerate", f"1000/{self.duration}",
                    "-start_number", "0",
                    "-i", str(self.input_folder / "%06d.png"),
                    "-vf", filters,
                    "-an", "-c:v", "libx264",
                    "-preset", "fast", "-crf", str(self.quality),
                    *(["-r", str(self.fps)] if self.fps is not None else []),
                    "-pix_fmt", "yuv420p",
                    "-movflags", "+faststart",
                    str(target),
                ],
                check=True,
            )
            target.replace(self.output_video)
