# Travel Map Visualization

[![Python Tests](https://github.com/cgrundman/travel-map-visualization/actions/workflows/tests.yml/badge.svg)](https://github.com/cgrundman/travel-map-visualization/actions/workflows/tests.yml)

This repo features visualization code for travel. Using a collection of submaps and metadata, plots are created with location goals. The submaps are colored based on "completion" and the points are highlighted in 3 modes: unvisited, active (latest data), and visited. Examples of images can be seen below:

<table style="width:100%; table-layout:fixed;">
  <tr>
    <td align="center">
      <img src="https://github.com/cgrundman/travel-map-visualization/blob/main/plots/us_1.png" height="150"/>
      <br><b><a href="https://github.com/cgrundman/travel-map-visualization/blob/main/plots/us_5.png">Full Image</a></b>
    </td>
    <td align="center">
      <img src="https://github.com/cgrundman/travel-map-visualization/blob/main/plots/de_1.png" height="150"/>
      <br><b><a href="https://github.com/cgrundman/travel-map-visualization/blob/main/plots/de_5.png">Full Image</a></b>
    </td>
    <td align="center">
      <img src="https://github.com/cgrundman/travel-map-visualization/blob/main/plots/eu_1.png" height="150"/>
      <br><b><a href="https://github.com/cgrundman/travel-map-visualization/blob/main/plots/eu_5.png">Full Image</a></b>
    </td>
    <td align="center">
      <img src="https://github.com/cgrundman/travel-map-visualization/blob/main/plots/ir_1.png" height="150"/>
      <br><b><a href="https://github.com/cgrundman/travel-map-visualization/blob/main/plots/ir_5.png">Full Image</a></b>
    </td>
  </tr>
  <tr>
    <td align="center">
      <img src="https://github.com/cgrundman/travel-map-visualization/blob/main/gifs/us_1.gif" height="150"/>
    </td>
    <td align="center">
      <img src="https://github.com/cgrundman/travel-map-visualization/blob/main/gifs/de_1.gif" height="150"/>
    </td>
    <td align="center">
      <img src="https://github.com/cgrundman/travel-map-visualization/blob/main/gifs/eu_1.gif" height="150"/>
    </td>
    <td align="center">
      <img src="https://github.com/cgrundman/travel-map-visualization/blob/main/gifs/ir_1.gif" height="150"/>
    </td>
  </tr>
</table>

All visited locations have date data included. For all dates present in the location files, an image is plotted. These images are then compiled into a GIF.

## Installation

### Clone the repository

```bash
git clone https://github.com/cgrundman/travel-map-visualization.git
cd travel-map-visualization
```

### Create a virtual environment

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Generate a map

```bash
python main.py
```

## Project Structure

| Directory | Description |
|---|---|
| `data/` | Geographic data and location loading |
| `metadata/` | Map configuration and metadata loading |
| `plotting/` | Map rendering and GIF generation |
| `colormap/` | Color palette generation |
| `utils/` | File management and utility functions |
| `plots/` | Generated static maps |
| `gifs/` | Generated animated maps |
| `eu/` | Europe map configuration and locations |
| `de/` | Germany map configuration and locations |
| `us/` | United States map configuration and locations |
| `ir/` | Iran map configuration and locations |

## Rendering Workflow

1. Load map-specific metadata and plotting configuration.
2. Load geographic boundaries and background maps.
3. Import location coordinates and visit dates.
4. Calculate regional completion and location status.
5. Render geographic layers, markers and decorative overlays.
6. Export static maps and optional animated GIFs.

## Map Configuration

Map selection and output settings are currently configured
in `main.py`.

| Parameter | Description |
|---|---|
| `PATH` | Map directory identifier |
| `small_map` | Generate a standard-resolution map |
| `small_gif` | Generate an animated travel history |
| `large_map` | Generate a high-resolution map |

## Acknowledgements

Resources:
 - [GeoPandas](https://geopandas.org/en/latest/index.html)
 - [National Parks System](https://www.nps.gov/index.htm)
 - [Google Maps](https://maps.google.com/)

Map Data and Shapefiles:
 - [geoBoundaries](https://www.geoboundaries.org/)

## License

[MIT](https://choosealicense.com/licenses/mit/)
