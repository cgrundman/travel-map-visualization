"""A compact, measured legend for first-visit period maps."""

from matplotlib.lines import Line2D
from matplotlib.offsetbox import AnchoredOffsetbox, DrawingArea, HPacker, TextArea, VPacker


def plot_review_legend(ax, config, review, colors, typography):
    text_style = dict(color=config.get("Text Color", "#e0cba5"),
                      fontsize=config.get("Font Size", 5), fontfamily="DejaVu Sans")

    def row(label, color, leader=False):
        symbol = DrawingArea(12, 6, 0, 0)
        if leader:
            symbol.add_artist(Line2D([2, 11], [3, 3], color=color, linewidth=.55))
        symbol.add_artist(Line2D([2 if leader else 5], [3], marker="o", color=color,
                                 markersize=2 if leader else 3.2, markeredgewidth=0,
                                 linestyle="none"))
        return HPacker(children=[symbol, TextArea(label, textprops=text_style)],
                       align="center", pad=0, sep=3)

    content = VPacker(children=[
        row("New visit (label)", typography["Font Color"], leader=True),
        row("Earlier visit", review.get("Previous Marker Color", colors["visited"])),
        row("Not yet visited", review.get("Unvisited Marker Color", colors["unvisited"])),
        TextArea("Color: new visits", textprops=text_style),
    ], align="left", pad=0, sep=3)
    legend = AnchoredOffsetbox(loc="upper left", child=content, pad=.65,
                               borderpad=0, frameon=True, prop={"size": text_style["fontsize"]},
                               bbox_to_anchor=config["Position"], bbox_transform=ax.transAxes)
    legend.patch.set_facecolor(config.get("Background", colors["bg_water"]))
    legend.patch.set_edgecolor(config.get("Border Color", colors["map_border"]))
    legend.patch.set_linewidth(.5)
    legend.set_zorder(90)
    ax.add_artist(legend)
    return legend
