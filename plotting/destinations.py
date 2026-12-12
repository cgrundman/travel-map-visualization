"""Destination classification, map markers and text labels."""

import matplotlib.patheffects as pe
import numpy as np
import pandas as pd

from plotting.label_layout import Label
from plotting.typography import effective_typography

LABEL_MODES = ("none", "active", "period", "all")


def resolve_label_mode(mode=None, *, annual=False, animation=False):
    if mode is not None:
        if mode not in LABEL_MODES:
            raise ValueError(f"Unknown label mode: {mode}")
        return mode
    return "period" if annual else "active" if animation else "none"


def classify_destinations(points, current_date):
    """Classify destinations by visit status."""

    dates = points["date"]

    masks = {
        "unvisited": dates.isna() | (dates > current_date),
        "visited": dates < current_date,
        "active": dates == current_date,
    }
    if "previously_visited" in points:
        previous = points["previously_visited"].fillna(False).astype(bool)
        masks["unvisited"] &= ~previous
        masks["previous"] = previous
    return masks


class DestinationRenderer:

    def __init__(
        self,
        colors,
        labels,
        scale,
        annual=False,
        label_mode=None,
        annual_review=None,
    ):
        self.colors = colors
        self.labels = labels
        self.scale = scale
        self.annual = annual
        self.annual_review = annual_review or {}
        self.frame_labels = []
        self.frame_markers = []
        self.label_mode = resolve_label_mode(label_mode, annual=annual)
        self.typography = {
            "Font Size": 5.5,
            "Font Family": "DejaVu Sans",
            "Font Weight": "normal",
            "Font Color": "black",
            "Outline Width": 1,
            "Outline Color": self.colors.get(
                "bg_land",
                self.colors["active"],
            ),
            "Horizontal Alignment": "center",
            "Vertical Alignment": "center",
        }

        self.typography.update(
            effective_typography(labels)
        )

    def begin_frame(self):
        self.frame_labels.clear()
        self.frame_markers.clear()

    def render(self, ax, points, current_date, zorder, typography=None, inset_bounds=None):
        """Draw destinations on either the main axes or an inset."""
        if points.empty:
            return

        masks = classify_destinations(points, current_date)
        if self.label_mode == "active":
            labelled = masks["active"]
        elif self.label_mode in ("period", "all"):
            labelled = masks["visited"] | masks["active"]
        else:
            labelled = masks["active"] & False

        for status, mask in masks.items():
            markers = points.loc[mask & ~labelled]
            if not markers.empty:
                self._plot_points(ax, markers, status, zorder)
        if labelled.any():
            self._plot_labels(ax, points.loc[labelled], zorder + 1, typography, inset_bounds)

    def _plot_points(self, ax, points, status, zorder):
        if points.empty:
            return

        radius = self.labels["Marker Size"] ** .5 / 2 + self.labels["Marker Border"] / 2
        self.frame_markers.extend((ax, geom.x, geom.y, radius) for geom in points.geometry)

        color = self.colors.get(status, self.colors.get("visited"))
        edgecolor = self.colors["active"]
        if status == "previous":
            color = self.annual_review.get("Previous Marker Color", color)
            edgecolor = self.annual_review.get("Marker Outline", edgecolor)
        elif self.annual_review and status == "unvisited":
            color = self.annual_review.get("Unvisited Marker Color", color)
            edgecolor = self.annual_review.get("Marker Outline", edgecolor)
        elif self.annual_review and status == "visited":
            color = self.colors["active"]
        points.plot(
            ax=ax,
            color=color,
            linewidth=self.labels["Marker Border"],
            edgecolors=edgecolor,
            markersize=self.labels["Marker Size"],
            alpha=1,
            zorder=zorder,
        )

    def _plot_labels(self, ax, points, zorder, typography=None, inset_bounds=None):
        """Render destination labels using map typography."""

        style = {**self.typography, **(typography or {})}

        for _, location in points.sort_values(
            "latitude",
            ascending=False,
        ).iterrows():

            lon = location.get("label_longitude")
            lat = location.get("label_latitude")

            missing = pd.isna(lon) or pd.isna(lat) or lon == "" or lat == ""
            if not missing and inset_bounds is not None:
                xmin, xmax, ymin, ymax = inset_bounds
                # Legacy expansion labels were often stored in main-map coordinates.
                missing = not (xmin <= lon <= xmax and ymin <= lat <= ymax)
            if missing:
                lon = location["geometry"].x
                lat = location["geometry"].y

            artist = ax.text(
                lon,
                lat,
                location["name"],
                fontsize=style["Font Size"],
                fontfamily=style["Font Family"],
                fontweight=style["Font Weight"],
                color=style["Font Color"],
                ha=style["Horizontal Alignment"],
                va=style["Vertical Alignment"],
                path_effects=[
                    pe.withStroke(
                        linewidth=style["Outline Width"],
                        foreground=style["Outline Color"],
                    )
                ],
                zorder=zorder,
            )
            self.frame_labels.append(Label(artist, location.geometry.x, location.geometry.y,
                                           bool(location.get("label_locked", False))))


def compute_adjusted_label_positions(ax, texts, loc_df):
    """
    Run adjust_text and extract adjusted label positions.
    """

    from adjustText import adjust_text
    from scipy.spatial.distance import pdist, squareform

    coords = np.array([(t.get_position()) for t in texts])
    dist_matrix = squareform(pdist(coords))

    threshold = 0.1
    cluster_indices = np.where((dist_matrix < threshold) & (dist_matrix > 0))
    cluster_indices = np.unique(cluster_indices[0])

    clustered_texts = [texts[i] for i in cluster_indices]

    adjust_text(
        clustered_texts,
        ax=ax,
        force_text=1.0,
        force_points=0.05,
        expand_text=(0.0, 10.0),
        expand_points=(1.5, 1.5),
        arrowprops={"arrowstyle": "-", "color": "gray", "lw": 0.5},
        lim=1000
    )

    # Extract adjusted positions
    adjusted_positions = []

    for text, (_, row) in zip(texts, loc_df.iterrows()):
        new_lon, new_lat = text.get_position()

        adjusted_positions.append({
            "name": row["name"],
            "label_longitude": new_lon,
            "label_latitude": new_lat
        })

    adjusted_loc_df = pd.DataFrame(adjusted_positions)

    loc_df["label_latitude"] = adjusted_loc_df["label_latitude"].apply(lambda x: f"{x:6.6f}")
    loc_df["label_longitude"] = adjusted_loc_df["label_longitude"].apply(lambda x: f"{x:6.6f}")

    loc_df = loc_df[['submap','latitude','longitude', 'label_latitude', 'label_longitude','date','name']]

    loc_df["date"] = pd.to_datetime(loc_df["date"], errors="coerce")
    loc_df["date"] = loc_df["date"].dt.strftime("%Y%m%d")
    loc_df["date"] = loc_df["date"].astype("Int64")  # nullable integer type

    loc_df.to_csv("locations_with_labels.csv", index=False, float_format="%.6f")

    return loc_df
