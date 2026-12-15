"""Calendar selections shared by render requests and the publication catalog."""

from calendar import monthrange
from dataclasses import dataclass
from datetime import date
import re


def parse_month(value):
    """Parse YYYY-MM, represented internally by the first of that month."""
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}", value):
        raise ValueError("Month must be YYYY-MM.")
    return date.fromisoformat(value + "-01")


@dataclass(frozen=True)
class RenderPeriod:
    kind: str
    key: str
    start: date
    end: date

    @property
    def subtitle(self):
        if self.kind == "year":
            return f"{self.key} · Year in review"
        if self.kind == "month":
            return f"{self.key} · Month in review"
        if self.start == self.end:
            return self.start.isoformat()
        return f"{self.start.isoformat()} – {self.end.isoformat()}"


def selected_period(args):
    """Return a first-visit period; legacy --date remains an as-of snapshot."""
    day = getattr(args, "day", None)
    if day is not None:
        return RenderPeriod("day", day.isoformat(), day, day)
    month = getattr(args, "month", None)
    if month is not None:
        end = month.replace(day=monthrange(month.year, month.month)[1])
        return RenderPeriod("month", month.isoformat()[:7], month, end)
    year = getattr(args, "year", None)
    if year is not None:
        return RenderPeriod("year", str(year), date(year, 1, 1), date(year, 12, 31))
    start = getattr(args, "start_date", None)
    if start is not None:
        end = args.end_date
        trip = getattr(args, "trip", None)
        return RenderPeriod("trip" if trip else "range",
                            trip or f"{start.isoformat()}_to_{end.isoformat()}", start, end)
    return None
