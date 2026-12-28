"""Measure WebP compression without reducing map resolution or editing render assets."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter

from PIL import Image, ImageChops, ImageStat

from utils.output_paths import WEB_ROOT
from publishing.history import publication_asset_path


def encode(source, target, *, lossless, quality):
    start = perf_counter()
    with Image.open(source) as image:
        if image.format != "WEBP":
            raise ValueError(f"Expected WebP source: {source}")
        image.save(target, "WEBP", lossless=lossless, quality=quality,
                   method=6 if lossless else 4, exact=True)
        with Image.open(target) as candidate:
            if candidate.size != image.size:
                raise ValueError("Compression changed the image dimensions.")
            # Compare RGBA, including hidden RGB values and alpha. No downsampling.
            diff = ImageChops.difference(image.convert("RGBA"), candidate.convert("RGBA"))
            identical = diff.getbbox(alpha_only=False) is None
            mean_error = sum(ImageStat.Stat(diff).mean[:3]) / 3 if not identical else 0
    original = Path(source).stat().st_size
    size = Path(target).stat().st_size
    return {"bytes": size, "saving_bytes": original - size,
            "saving_percent": round(100 * (original - size) / original, 2),
            "pixel_identical": identical, "mean_rgb_error": round(mean_error, 3),
            "seconds": round(perf_counter() - start, 2)}


def optimize_staged_webp(path):
    """Replace only a staged copy, and only with a smaller pixel-identical encoding."""
    path = Path(path)
    with TemporaryDirectory(prefix=".webp-", dir=path.parent) as temporary:
        candidate = Path(temporary) / "optimized.webp"
        result = encode(path, candidate, lossless=True, quality=80)
        if result["pixel_identical"] and result["saving_bytes"] > 0:
            candidate.replace(path)
            return result["saving_bytes"]
    return 0


def benchmark(source, output, lossy_quality=None):
    source, output = Path(source), Path(output)
    if output.exists():
        raise ValueError(f"Benchmark output already exists: {output}")
    output.mkdir(parents=True)
    results = {"source": str(source), "original_bytes": source.stat().st_size,
               "lossless_method6": encode(source, output / "lossless.webp", lossless=True, quality=80)}
    if lossy_quality is not None:
        results["lossy_sample"] = encode(source, output / f"lossy-q{lossy_quality}.webp",
                                         lossless=False, quality=lossy_quality)
    return results


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset-dir", type=Path, default=WEB_ROOT)
    parser.add_argument("--map", choices=("eu", "de", "us", "ir"), required=True)
    parser.add_argument("--kind", choices=("year", "month", "trip", "overview"), required=True)
    parser.add_argument("--key", required=True, help="Canonical period/trip ID, or overview.")
    parser.add_argument("--output-dir", type=Path, help="Optional NEW directory for full-resolution comparison images.")
    parser.add_argument("--lossy-quality", type=int, help="Optional lossy comparison only (1–100).")
    args = parser.parse_args(argv)
    if args.lossy_quality is not None and not 1 <= args.lossy_quality <= 100:
        parser.error("--lossy-quality must be between 1 and 100.")
    if not args.key or "/" in args.key or "\\" in args.key or args.key in (".", ".."):
        parser.error("Use a canonical asset key.")
    source = args.asset_dir / publication_asset_path(args.map, args.kind, args.key)
    try:
        if not source.resolve().is_relative_to(args.asset_dir.resolve()):
            raise ValueError("Source must remain inside asset directory.")
        if args.output_dir:
            if args.output_dir.resolve().is_relative_to(args.asset_dir.resolve()):
                raise ValueError("Comparison directory must be outside the rendered asset directory.")
            result = benchmark(source, args.output_dir, args.lossy_quality)
        else:
            with TemporaryDirectory(prefix="atlas-webp-") as temp:
                result = benchmark(source, Path(temp) / "comparison", args.lossy_quality)
        print(json.dumps(result, indent=2))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Benchmark stopped: {exc}\n")


if __name__ == "__main__":
    main()
