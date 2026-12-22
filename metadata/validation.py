"""Validate rendering metadata before it reaches Matplotlib."""

import math
from numbers import Real

from matplotlib.colors import is_color_like
from matplotlib.font_manager import FontProperties


def _require(condition, field, message):
    if not condition:
        raise ValueError(f"{field}: {message}")


def _number(value):
    return isinstance(value, Real) and not isinstance(value, bool) and math.isfinite(value)


def _numbers(values, count):
    return isinstance(values, (list, tuple)) and len(values) == count and all(
        _number(value) for value in values
    )


def _color(value, field):
    _require(is_color_like(value), field, "invalid color")


def _dimension(value):
    if _number(value):
        return value > 0
    if isinstance(value, str) and value.endswith("%"):
        try:
            number = float(value[:-1])
            return math.isfinite(number) and number > 0
        except ValueError:
            pass
    return False


def _font(style, field, size, family, weight):
    if size in style:
        _require(_number(style[size]) and style[size] > 0, field, "font size must be positive")
    if family in style:
        _require(isinstance(style[family], str) and bool(style[family].strip()), field, "font family must be a nonempty string")
    if weight in style:
        try:
            FontProperties(weight=style[weight])
        except (ValueError, TypeError) as exc:
            raise ValueError(f"{field}: invalid font weight") from exc


def _validate_label_style(config, field):
    _require(isinstance(config, dict), field, "must be an object")
    typography = config.get("Typography", {})
    _font(typography, f"{field}.Typography", "Font Size", "Font Family", "Font Weight")
    for color in ("Font Color", "Outline Color"):
        if color in typography:
            _color(typography[color], f"{field}.Typography.{color}")
    if "Outline Width" in typography:
        width = typography["Outline Width"]
        _require(_number(width) and width >= 0, f"{field}.Typography", "Outline Width must be nonnegative")

    grid = config.get("Grid", {})
    _require(isinstance(grid, dict), f"{field}.Grid", "must be an object")
    if "Enabled" in grid:
        _require(isinstance(grid["Enabled"], bool), f"{field}.Grid.Enabled", "must be a boolean")
    if "Connect Offset Labels" in grid:
        _require(isinstance(grid["Connect Offset Labels"], bool), f"{field}.Grid.Connect Offset Labels", "must be a boolean")
    for dimension in ("Cell Width", "Cell Height", "Maximum Displacement", "Padding", "Leader Threshold", "Edge Clearance"):
        if dimension in grid:
            value = grid[dimension]
            _require(_number(value) and (value > 0 if dimension.startswith("Cell") else value >= 0),
                     f"{field}.Grid.{dimension}", "invalid grid dimension")

    if "Glyph Height Ratio" in grid:
        ratio = grid["Glyph Height Ratio"]
        _require(_number(ratio) and 0 < ratio <= 1, f"{field}.Grid.Glyph Height Ratio", "must be in (0, 1]")
    if "Fit Text" in grid:
        _require(isinstance(grid["Fit Text"], str) and bool(grid["Fit Text"].strip()),
                 f"{field}.Grid.Fit Text", "must be nonempty")



def validate_metadata(meta):
    """Raise a field-specific error for invalid rendering configuration."""
    names = set()
    for index, region in enumerate(meta["Submaps"]):
        field = f"Submaps[{index}]"
        name = region.get("Name")
        _require(isinstance(name, str) and bool(name.strip()) and name not in names,
                 field, "Name must be nonempty and unique")
        names.add(name)
        _color(region.get("Color"), f"{field}.Color")
        _require(isinstance(region.get("Background", False), bool), field,
                 "Background must be a boolean")

    for key, value in meta["Colors"].items():
        _color(value, f"Colors.{key}")

    styles = meta["Text Styles"]
    for key, style in styles.items():
        field = f"Text Styles.{key}"
        _font(style, field, "fontsize", "fontfamily", "fontweight")
        for color in ("color", "outline_c"):
            if color in style:
                _color(style[color], f"{field}.{color}")
        if "outline" in style:
            _require(_number(style["outline"]) and style["outline"] >= 0, field,
                     "outline width must be nonnegative")

    def labels(entries, field):
        for index, label in enumerate(entries):
            location = f"{field}[{index}]"
            _require("Background" not in label, location,
                     "Background belongs in Submaps, not text")
            _require(label.get("type") in styles, location, "unknown text style")
            _require(isinstance(label.get("text"), str), location, "text must be a string")
            _require(_number(label.get("x")) and _number(label.get("y")), location,
                     "x and y must be finite numbers")

    labels(meta["Text"], "Text")

    _validate_label_style(meta["Labels"], "Labels")

    rendering = meta.get("Rendering", {})
    _require(isinstance(rendering, dict), "Rendering", "must be an object")
    for field in ("Minimum Label Pixel Height", "DPI Step", "Minimum DPI", "Maximum DPI"):
        if field in rendering:
            _require(_number(rendering[field]) and rendering[field] > 0,
                     f"Rendering.{field}", "must be positive")
    _require(100 <= rendering.get("Minimum DPI", 300) <= rendering.get("Maximum DPI", 600) <= 600,
             "Rendering", "DPI bounds must be between 100 and 600")
    if "Measurement Text" in rendering:
        _require(isinstance(rendering["Measurement Text"], str) and bool(rendering["Measurement Text"].strip()),
                 "Rendering.Measurement Text", "must be nonempty")

    for index, expansion in enumerate(meta["Expansions"]):
        field = f"Expansions[{index}]"
        if "Labels" in expansion:
            _validate_label_style(expansion["Labels"], f"{field}.Labels")
        coords = expansion.get("Coords")
        _require(_numbers(coords, 4) and coords[0] < coords[1] and coords[2] < coords[3],
                 field, "Coords must contain increasing longitude and latitude bounds")
        _require(_numbers(expansion.get("bbox_to_anchor"), 4), field,
                 "bbox_to_anchor must contain four finite numbers")
        dimensions = expansion.get("height/width")
        _require(isinstance(dimensions, list) and len(dimensions) == 2 and all(map(_dimension, dimensions)),
                 field, "height/width must contain two positive dimensions")
        submaps = expansion.get("Submaps")
        _require(isinstance(submaps, list) and bool(submaps) and all(name in names for name in submaps),
                 field, "Submaps must reference configured submaps")
        title = expansion.get("Text")
        if isinstance(title, list):
            labels(title, f"{field}.Text")
        else:
            _require(isinstance(title, str) and _number(expansion.get("x")) and _number(expansion.get("y")),
                     field, "string Text requires finite x and y coordinates")

    if "Inset Layout" in meta:
        layout = meta["Inset Layout"]
        _require(isinstance(layout, dict), "Inset Layout", "must be an object")
        for field in ("Gap Points", "Margin Points"):
            if field in layout:
                _require(_number(layout[field]) and layout[field] >= 0,
                         f"Inset Layout.{field}", "must be nonnegative")
        rows = layout.get("Top Rows", [])
        bottom = layout.get("Bottom Row", [])
        _require(isinstance(rows, list) and all(isinstance(row, list) for row in rows)
                 and isinstance(bottom, list), "Inset Layout", "expected rows of expansion names")
        anchored_left = layout.get("Anchored Left", [])
        _require(
            isinstance(anchored_left, list),
            "Inset Layout",
            "Anchored Left must be a list of expansion names"
        )
        selected = [
            name
            for row in rows + [bottom, anchored_left]
            for name in row
        ]
        titles = [e["Text"] for e in meta["Expansions"] if isinstance(e["Text"], str)]
        _require(all(isinstance(n, str) and titles.count(n) == 1 for n in selected)
                 and len(set(selected)) == len(selected), "Inset Layout", "unknown or duplicate expansion name")

    expansion_style = meta["Expanion Properties"]["Text"]
    _font(expansion_style, "Expanion Properties.Text", "size", "font", "weight")
    _color(expansion_style.get("color"), "Expanion Properties.Text.color")
