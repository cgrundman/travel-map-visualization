import math
import os
import random
import re
from pathlib import Path
from time import perf_counter

import arabic_reshaper
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import numpy as np
from bidi.algorithm import get_display
from matplotlib import patches
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
from matplotlib.patches import Rectangle
from mpl_toolkits.axes_grid1.inset_locator import inset_axes

from colormap.cmap_maker import CustomCmap
from plotting.assets import AssetCache
from plotting.canvas import defer_canvas_draws
from plotting.destinations import DestinationRenderer
from plotting.label_layout import layout_labels
from plotting.inset_layout import align_inset_rows
from plotting.review_legend import plot_review_legend
from plotting.png_export import save_cropped_raster
from plotting.regions import (
    calculate_regional_ratios,
    resolve_color_mode,
)
from plotting.typography import effective_typography, expansion_labels

random.seed(5)

class PlotManager:
    def __init__(
        self,
        points_gdf,
        submaps,
        expansions,
        meta_data,
        path,
        scale,
        annual=False,
        color_mode=None,
        assets=None,
        label_mode=None,
        empty_as_unvisited=False,
        label_placement=None,
        label_debug=False,
        dpi=None,
        profile=False,
    ):
        self.profile = profile
        self.render_profile = {}
        self.assets = assets if assets is not None else AssetCache()
        self.points_gdf = points_gdf
        self.submaps = submaps
        self.expansions = expansions
        self.annual = annual
        self.year_review = annual and "previously_visited" in points_gdf
        self.review_style = meta_data.get("Annual Review", {}) if self.year_review else {}
        self.empty_as_unvisited = empty_as_unvisited
        self.color_mode = resolve_color_mode(
            color_mode,
            annual=self.annual,
        )
        self.meta_data = meta_data
        self.path = path
        self.plot_scale = scale
        self.dpi = dpi if dpi is not None else 100 * scale

        # Extract metadata fields for plotting
        self.text = meta_data["Text"]
        self.text_styles = meta_data["Text Styles"]
        self.plotting = meta_data["Plotting"]
        self.colors = meta_data["Colors"]
        self.labels = meta_data["Labels"]
        self.grid_settings = self.labels.get("Grid", {}).copy()
        if "Leader Threshold" in self.review_style:
            self.grid_settings["Leader Threshold"] = self.review_style["Leader Threshold"]
        self.label_placement = label_placement or ("grid" if self.grid_settings.get("Enabled", False) else "manual")
        self.label_debug = label_debug
        self.label_report = None
        self.inset_grid_settings = {}
        self.inset_axes_indices = {}
        self.borders = meta_data["Borders"]
        self.expansion_props = meta_data["Expanion Properties"]

        self.destination_renderer = DestinationRenderer(
            colors=self.colors,
            labels=self.labels,
            scale=self.plot_scale,
            annual=self.annual,
            label_mode=label_mode,
            annual_review=self.review_style,
        )

    def generate_plot(
        self,
        current_date,
        output_path: Path,
        row=None,
    ):
        """Render a travel map to the specified PNG file."""

        if row is not None:
            print(f"{current_date.date()} - {row['name']}")
        else:
            print(f"Rendering map for {current_date.date()}")

        start = perf_counter()
        self.render_profile = {}
        fig, ax = self._initialize_plot()

        try:
            with defer_canvas_draws(fig.canvas):
                self._render_figure(fig, ax, current_date, output_path)
        finally:
            plt.close(fig)
        self.render_profile["total"] = perf_counter() - start
        if self.profile:
            print("Render profile (s): " + ", ".join(f"{key}={value:.3f}" for key, value in self.render_profile.items()))

    def _render_figure(self, fig, ax, current_date, output_path):
        start = perf_counter()
        self.destination_renderer.begin_frame()
        self.inset_grid_settings = {}
        self.inset_axes_indices = {}
        self.label_report = None
        # Prepare destination data
        self.points_working = self.points_gdf.copy(deep=True)

        self._find_ratios(current_date)

        points_main = self._exclude_expansion_points(
            self.points_working
        )

        # Render geographic layers
        self._plot_submaps(
            ax,
            self.submaps,
            zorder=30,
        )

        self._plot_overlay(
            ax,
            zorder=40,
        )

        # Render expansion maps
        self._plot_expansions(
            ax,
            current_date,
            self.points_working,
            zorder=50,
        )

        # Render decorative text
        self._plot_text(
            ax,
            self.text,
            zorder=60,
        )

        if self.review_style.get("Legend") and self.color_mode == "binary" and self.destination_renderer.label_mode in ("period", "all"):
            plot_review_legend(ax, self.review_style["Legend"], self.review_style,
                               self.colors, self.destination_renderer.typography)

        # Select destinations for the main map
        if self.destination_renderer.label_mode != "none":
            points = points_main
        else:
            points = self.points_working

        # Render destination labels and markers
        self.destination_renderer.render(
            ax,
            points,
            current_date,
            zorder=70,
        )

        # Preserve geographic extent
        if not points_main.empty:
            points_main["geometry"].plot(
                ax=ax,
                color="black",
                linewidth=0,
                markersize=self.labels["Marker Size"],
                alpha=0,
            )

        # Render regional flags
        self._plot_flags(ax)

        self.render_profile["layers"] = perf_counter() - start
        # Finalize and save the image
        self._finalize_and_save_plot(
            fig,
            ax,
            output_path,
        )

    def _initialize_plot(self):
        fig, ax = plt.subplots(
            figsize=(
                self.plotting["Figure Size"][0],
                self.plotting["Figure Size"][1],
            ), 
            dpi=self.dpi
        )
        fig.patch.set_facecolor(self.colors["bg"])
        return fig, ax

       
    def _plot_text(self, ax, text, zorder):

        for label in text:

            prepared_text = self.prepare_text(label["text"])

            style = self.text_styles[label["type"]].copy()
            if label["type"] in ("Submap Label", "Submap Label Correct"):
                style.update(getattr(self, "review_style", {}).get("Region Typography", {}))

            outline = style.pop("outline", 0)
            outline_c = style.pop("outline_c", "black")

            ax.text(
                label["x"],
                label["y"],
                prepared_text,
                transform=ax.transAxes,
                path_effects=[
                    pe.withStroke(
                        linewidth=outline,
                        foreground=outline_c,
                    )
                ] if outline else [],
                ha=style.pop("ha", "center"),
                va=style.pop("va", "center"),
                zorder=zorder,
                alpha=1,
                **style
            )

    def prepare_text(self, text):

        # Arabic/Persian Unicode blocks
        contains_rtl = re.search(
            r'[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]',
            text
        )

        if contains_rtl:
            text = arabic_reshaper.reshape(text)
            text = get_display(text)

        return text


    def _plot_background(self, ax, zorder):
        # Background Map Plotting
        for bgmap in self.bgmaps:

            shapefile_path = os.path.join(self.path, "bg_maps", f"{bgmap}.shp")
            bgmap_gdf = self.assets.geometry(shapefile_path)

            # Base fill
            bgmap_gdf.plot(
                ax=ax,
                facecolor=self.colors["bg_land"],
                edgecolor="none",
                zorder=zorder
            )

            # BG Map Borders
            for lw, alpha in self.borders["Background Map"]:
                bgmap_gdf.plot(ax=ax, facecolor="none", edgecolor=(self.colors["bg_land_border"], alpha), linewidth=lw, zorder=zorder+1)

            # Water Borders
            for lw, alpha in self.borders["Water"]:
                bgmap_gdf.plot(ax=ax, facecolor="none", edgecolor=(self.colors["bg_water_border"], alpha), linewidth=lw, zorder=3)

    def _find_ratios(self, current_date):
        """Calculate regional coloration."""

        self.ratios = calculate_regional_ratios(
            points=self.points_gdf,
            submaps=self.submaps,
            current_date=current_date,
            mode=self.color_mode,
            empty_as_unvisited=getattr(self, "empty_as_unvisited", False),
        )

    def _plot_submaps(self, ax, submaps, zorder):

        # Plot Region for water
        min_lon, max_lon = self.plotting["Plotting Area"]["xlims"][0], self.plotting["Plotting Area"]["xlims"][1]
        min_lat, max_lat = self.plotting["Plotting Area"]["ylims"][0], self.plotting["Plotting Area"]["ylims"][1]
        width = max_lon - min_lon
        height = max_lat - min_lat
        rect = patches.Rectangle(
            (min_lon, min_lat),   # bottom-left corner
            width,
            height,
            facecolor=self.colors["bg_water"],
            alpha=1
        )
        ax.add_patch(rect)
                
        # Submap Plotting
        for submap in submaps:

            name = submap["Name"]

            shapefile_path = os.path.join(self.path, "submaps", f"{name}.shp")
            submap_gdf = self.assets.geometry(shapefile_path)

            
            ratio = self.ratios[submap["Name"]]
            #ratio = 1
            #print(submap["Name"], ratio)
            color = CustomCmap(self.colors["map_dark"], submap["Color"]).value(ratio)

            submap_gdf.plot(
                ax=ax,
                facecolor=color,
                edgecolor="none",
                zorder=zorder
            )

            # Base fill
            submap_gdf.plot(
                ax=ax,
                facecolor=color,
                edgecolor="none",
                zorder=zorder+1
            )

            # Border Map Layers
            for lw, alpha in self.borders["Submap"]:
                submap_gdf.plot(
                    ax=ax,
                    facecolor="none",
                    edgecolor=(self.colors["map_border"], alpha),
                    linewidth=lw,
                    zorder=zorder+2
                )

            # Water Borders
            for lw, alpha in self.borders["Water"]:
                submap_gdf.plot(
                    ax=ax, 
                    facecolor="none", 
                    edgecolor=(self.colors["bg_water_border"], alpha), 
                    linewidth=lw, 
                    zorder=1
                )

    def _plot_overlay(self, ax, zorder, alpha=1.0):

        svg_path = f"{self.path}/overlay.svg"

        img = self.assets.overlay(svg_path)

        xmin, xmax = self.plotting["Plotting Area"]["xlims"]
        ymin, ymax = self.plotting["Plotting Area"]["ylims"]

        ax.imshow(
            img,
            extent=[xmin, xmax, ymin, ymax],
            origin="upper",
            aspect="auto",
            alpha=alpha,
            zorder=zorder
        )

    def _plot_expansions(self, ax, current_date, points_gdf, zorder):

        for index, expansion in enumerate(self.expansions):
        
            xmin, xmax, ymin, ymax = expansion["Coords"]
            bbox_to_anchor = expansion["bbox_to_anchor"]
            height, width = expansion["height/width"]

            # Create inset
            ax_inset = inset_axes(
                ax,
                width=width,
                height=height,
                bbox_to_anchor=bbox_to_anchor,
                bbox_transform=ax.transAxes,
                loc="lower left"
            )

            submaps_filtered = [
                submap.copy()
                for submap in self.submaps
                if submap["Name"] in expansion["Submaps"]
            ]

            self._plot_submaps(
                ax_inset,
                submaps_filtered,
                zorder,
            )

            # Apply the same overlay as the main map
            inset_aspect = ax_inset.get_aspect()

            self._plot_overlay(
                ax_inset,
                zorder=zorder + 3,
            )

            ax_inset.set_aspect(inset_aspect)

            # Find contained points
            points_in_expansion = points_gdf.cx[
                xmin:xmax,
                ymin:ymax
            ].copy()

            local_labels = expansion_labels(self.labels, expansion)
            local_typography = effective_typography(local_labels)
            self.inset_grid_settings[ax_inset] = {**local_labels.get("Grid", {}),
                "Outline Width": local_typography.get("Outline Width", self.destination_renderer.typography["Outline Width"])}
            if "Leader Threshold" in self.review_style:
                self.inset_grid_settings[ax_inset]["Leader Threshold"] = self.review_style["Leader Threshold"]
            self.inset_axes_indices[ax_inset] = index
            self.destination_renderer.render(
                ax_inset,
                points_in_expansion,
                current_date,
                zorder=zorder + 4,
                typography=local_typography,
                inset_bounds=(xmin, xmax, ymin, ymax),
            )

            ax_inset.set_facecolor(self.colors["bg_water"])

            for spine in ax_inset.spines.values():
                spine.set_visible(False)

            # Zoom to Berlin
            ax_inset.set_xlim(xmin, xmax)
            ax_inset.set_ylim(ymin, ymax)

            frame = Rectangle(
                (0, 0),                  # Lower-left corner in axes coordinates
                1,                       # Width (100% of inset)
                1,                       # Height (100% of inset)
                transform=ax_inset.transAxes,
                facecolor="none",
                edgecolor=self.colors["map_border"],
                linewidth=self.expansion_props["Borders"]["width"],
                clip_on=False,
                zorder=zorder + 6
            )

            ax_inset.add_patch(frame)

            # Remove ticks
            ax_inset.set_xticks([])
            ax_inset.set_yticks([])

            ax.tick_params(
                left=False,
                bottom=False,
                labelleft=False,
                labelbottom=False
            )

            if "outline" in expansion:
                pass
            else:
                expansion["outline"] = 0
                expansion["outline_c"] = "black"

            if isinstance(expansion["Text"], list):
                self._plot_text(
                    ax_inset,
                    expansion["Text"],
                    zorder=zorder + 4,
                )

            else:
                style = self.expansion_props["Text"].copy()
                style.update(getattr(self, "review_style", {}).get("Inset Typography", {}))

                ax_inset.text(
                    expansion["x"],
                    expansion["y"],
                    self.prepare_text(expansion["Text"]),
                    transform=ax_inset.transAxes,
                    color=style["color"],
                    fontsize=style["size"],
                    fontfamily=style.get("font", "DejaVu Sans"),
                    fontweight=style.get("weight", 600),
                    ha=style.get("ha", "center"),
                    va=style.get("va", "center"),
                    zorder=zorder + 4,
                    path_effects=[
                        pe.withStroke(
                            linewidth=expansion.get("outline", 0),
                            foreground=expansion.get(
                                "outline_c",
                                "black",
                            ),
                        )
                    ],
                )

    
    def _plot_flags(self, ax):
        flag_scale = self.meta_data["Flags"]["Scale"]
        flag_radius = self.meta_data["Flags"]["Radius"]
        flag_linewidth = self.meta_data["Flags"]["Linewidth"]
        flag_positon = self.meta_data["Flags"]["Position"]
        border_color = self.meta_data["Flags"]["Linecolor"]
        
        png_files = [f for f in os.listdir(f"{self.path}/submaps") if f.lower().endswith(".png")]
        png_files.sort()
        for i, file in enumerate(png_files):
            frameon = False

            ratio = self.ratios[file[:2]]
            #ratio=1
            if ratio > 1:
                frameon = True

            # Create color image
            if ratio > 0.5:
                #beta = ratio*2 - 1
                beta = 1
            else:
                beta = 0
            img = self.assets.flag(Path(self.path) / "submaps" / file)
            rounded_mask = img[:, :, 3].copy()
            img[:,:,3] = img[:,:,3]*beta

            # Create grayscale image
            if ratio == 0:
                alpha = 0
            else:
                #alpha = ratio*2
                alpha = 1
            gray = np.dot(img[...,:3], [0.587, 0.299, 0.114])
            gray_rgb = np.stack((gray, gray, gray), axis=-1)

            # Copy the alpha channel from original image (rounded corners)
            alpha_channel = np.ones(gray_rgb.shape[:2]) * alpha  # preserve transparency and scale by alpha
            alpha_channel = np.multiply(alpha_channel, rounded_mask)
            
            # Combine grayscale with rounded alpha
            gray_rgba = np.dstack([gray_rgb, alpha_channel])

            row = math.floor(i / flag_positon["num_in_row"])
            column = i - flag_positon["num_in_row"]*row


            x_position = flag_positon["x_start"] + flag_positon["x_spacing"]*column
            y_position = flag_positon["y_start"] - flag_positon["y_spacing"]*row

            img_position = (x_position, y_position)

            imagebox_gry = AnnotationBbox(
                OffsetImage(gray_rgba, zoom=flag_scale), 
                img_position, 
                frameon=False, 
                xycoords='axes fraction'
            )
            ax.add_artist(imagebox_gry)

            imagebox_img = AnnotationBbox(
                OffsetImage(img, zoom=flag_scale), 
                img_position, 
                frameon=frameon, 
                xycoords='axes fraction',
                pad=0.1,                      # space between image and border
                bboxprops={
                    "edgecolor": border_color,   # border color
                    "linewidth": flag_linewidth, # border thickness
                    "boxstyle": f"round,pad=0.3,rounding_size={flag_radius}",  
                                              # rounded corners
                    "facecolor": border_color,   # background behind image
                    "alpha": 1.0                 # border opacity
                }
            )
            ax.add_artist(imagebox_img)

    def _finalize_and_save_plot(
        self,
        fig,
        ax,
        output_path: Path,
    ):
        """Crop and save a rendered map directly to PNG."""

        output_path = Path(output_path)

        try:
            output_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )

            ax.set_xlim(
                self.plotting["Plotting Area"]["xlims"]
            )

            ax.set_ylim(
                self.plotting["Plotting Area"]["ylims"]
            )

            ax.set_axis_off()

            start = perf_counter()
            if self.meta_data.get("Inset Layout"):
                named_axes = {self.expansions[index]["Text"]: inset
                              for inset, index in self.inset_axes_indices.items()
                              if isinstance(self.expansions[index]["Text"], str)}
                align_inset_rows(fig, ax, named_axes, self.meta_data["Inset Layout"])
            if self.destination_renderer.frame_labels and (
                self.label_placement == "grid" or self.label_debug or self.grid_settings.get("Connect Offset Labels", False)
            ):
                settings = dict(self.grid_settings)
                settings["Outline Width"] = self.destination_renderer.typography["Outline Width"]
                self.label_report = layout_labels(
                    fig, self.destination_renderer.frame_labels,
                    self.destination_renderer.frame_markers, self.plotting["Cropping"],
                    settings, automatic=self.label_placement == "grid", debug=self.label_debug,
                    axis_settings=self.inset_grid_settings,
                )
                for entry in self.label_report["axes"]:
                    entry["expansion"] = self.inset_axes_indices.get(fig.axes[entry["axis"]])
                print(f"Label layout: {self.label_report['placed']} labels, "
                      f"{self.label_report['moved']} moved, "
                      f"{len(self.label_report['unresolved'])} unresolved")
                print(f"Leaders: {self.label_report['leader_lines']} drawn, "
                      f"{self.label_report['leaders_suppressed']} omitted to avoid crossings; "
                      f"{self.label_report['offset_markers']} offset markers")
                if self.label_report["suppressed_leader_labels"]:
                    print("Leader review: " + ", ".join(self.label_report["suppressed_leader_labels"]))
                if self.label_report["unresolved"]:
                    print("Review: " + ", ".join(self.label_report["unresolved"]))

            self.render_profile["layout"] = perf_counter() - start
            start = perf_counter()
            save_cropped_raster(fig, output_path, self.plotting["Cropping"])
            self.render_profile[output_path.suffix.lstrip(".")] = perf_counter() - start

        finally:
            plt.close(fig)
        
    def _exclude_expansion_points(self, points_gdf):
        points_filtered = points_gdf.copy()
        for expansion in self.expansions:
            xmin, xmax, ymin, ymax = expansion["Coords"]
            inside_expansion = points_filtered.cx[xmin:xmax, ymin:ymax].index
            points_filtered = points_filtered.drop(index=inside_expansion)
        
        return points_filtered
