"""Load and validate named date-range map configurations."""

import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from plotting.regions import COLOR_MODES

MAP_CODES = ("us", "de", "eu", "ir")
DEFAULT_TRIP_FILE = Path("trips.json")


@dataclass(frozen=True)
class Trip:
    key: str
    title: str
    map: str
    start: date
    end: date
    scale: int = 3
    color_mode: str = "binary"
    scale_explicit: bool = False


def _unique_object(pairs):
    """Reject duplicate JSON keys instead of silently overwriting them."""
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key!r}.")
        result[key] = value
    return result


def _trip_date(value, field):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a date in YYYY-MM-DD format.")  # noqa: TRY004
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError(f"{field} must be a date in YYYY-MM-DD format.") from exc
    if parsed.isoformat() != value:
        raise ValueError(f"{field} must be a date in YYYY-MM-DD format.")
    if not 1678 <= parsed.year <= 2261:
        raise ValueError(f"{field} must be between 1678 and 2261.")
    return parsed


def _parse_trip(key, config):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_-]*", key):
        raise ValueError("Trip IDs must contain only letters, digits, hyphens and underscores.")
    if not isinstance(config, dict):
        raise ValueError("Trip configuration must be a JSON object.")  # noqa: TRY004

    required = {"title", "map", "start", "end"}
    allowed = required | {"scale", "color_mode"}
    missing = required - config.keys()
    unknown = config.keys() - allowed
    if missing:
        raise ValueError(f"Missing fields: {', '.join(sorted(missing))}.")
    if unknown:
        raise ValueError(f"Unknown fields: {', '.join(sorted(unknown))}.")

    title = config["title"]
    if not isinstance(title, str) or not title.strip():
        raise ValueError("title must be a non-empty string.")
    map_code = config["map"]
    if map_code not in MAP_CODES:
        raise ValueError(f"map must be one of {', '.join(MAP_CODES)}.")
    start = _trip_date(config["start"], "start")
    end = _trip_date(config["end"], "end")
    if start > end:
        raise ValueError("Start date must not exceed end date.")

    scale = config.get("scale", 3)
    if type(scale) is not int or not 1 <= scale <= 5:
        raise ValueError("scale must be an integer between 1 and 5.")
    color_mode = config.get("color_mode", "binary")
    if color_mode not in COLOR_MODES:
        raise ValueError(f"color_mode must be one of {', '.join(COLOR_MODES)}.")

    return Trip(key, title, map_code, start, end, scale, color_mode, "scale" in config)


def load_trips(path=DEFAULT_TRIP_FILE):
    """Return all named trips, raising ValueError for invalid configuration."""
    path = Path(path)
    try:
        with path.open(encoding="utf-8") as file:
            config = json.load(file, object_pairs_hook=_unique_object)
    except (OSError, ValueError) as exc:
        raise ValueError(f"Cannot load trip file {path}: {exc}") from exc

    if not isinstance(config, dict):
        raise ValueError(f"Trip file {path} must contain a JSON object.")  # noqa: TRY004

    trips = {}
    for key, entry in config.items():
        try:
            trips[key] = _parse_trip(key, entry)
        except ValueError as exc:
            raise ValueError(f"Trip {key!r} in {path}: {exc}") from exc
    return trips


def get_trip(key, path=DEFAULT_TRIP_FILE):
    """Find a named trip or report the available IDs."""
    trips = load_trips(path)
    if key not in trips:
        available = ", ".join(sorted(trips)) or "(none)"
        raise ValueError(f"Unknown trip {key!r}. Available trips: {available}.")
    return trips[key]
