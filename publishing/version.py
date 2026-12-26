"""Version shared by the atlas website and release tooling."""

import re
from pathlib import Path

VERSION_FILE = Path(__file__).resolve().parents[1] / "VERSION"


def validate_version(value):
    if not isinstance(value, str) or not re.fullmatch(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)", value):
        raise ValueError("Version must use MAJOR.MINOR.PATCH, for example 0.1.0.")
    return value


def read_version(path=VERSION_FILE):
    return validate_version(Path(path).read_text(encoding="utf-8").strip())
