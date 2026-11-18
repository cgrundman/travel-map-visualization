"""Measure production PNG rendering time without retaining generated outputs."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import perf_counter


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--maps", nargs="+", choices=("de", "eu", "us", "ir"),
                        default=["de", "eu", "us", "ir"])
    parser.add_argument("--scale", type=int, choices=range(1, 6), default=1)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    env = dict(os.environ, MPLBACKEND="Agg")
    with tempfile.TemporaryDirectory() as output:
        for code in args.maps:
            start = perf_counter()
            subprocess.run(
                [sys.executable, "main.py", "-m", code, "-s", str(args.scale),
                 "--output-dir", output, "--name", code],
                cwd=root, env=env, check=True,
            )
            size = (Path(output) / f"{code}.png").stat().st_size
            print(f"{code}: {perf_counter() - start:.2f} s, {size / 1024**2:.2f} MiB",
                  flush=True)


if __name__ == "__main__":
    main()
