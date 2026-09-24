import geopandas as gpd
import pandas as pd
from shapely.geometry import Point


class PointsLoader:
    def __init__(self, path):
        self.path = path

    def load(self):
        """
        Loads and returns a cleaned GeoDataFrame with a datetime 'date' column and a Point geometry column.
        """
        csv_path = f"{self.path}/locations.csv"
        df = pd.read_csv(csv_path)

        self.validate_coordinates(df)

        # Parse 'date' column; replace invalid (e.g., 0) with NaT
        df['date'] = pd.to_datetime(df['date'], format='%Y%m%d', errors='coerce')

        # Convert submap names to strings if needed
        df["submap"] = df["submap"].astype(str).str.zfill(2)

        # Create geometry column
        geometry = [Point(xy) for xy in df[['longitude', 'latitude']].values]
        gdf = gpd.GeoDataFrame(df, geometry=geometry)

        # Set CRS to WGS84 (EPSG:4326)
        gdf.set_crs(epsg=4326, inplace=True)

        return gdf

    @staticmethod
    def validate_coordinates(df):
        """Validate geographic coordinates against WGS84 bounds."""

        bounds = {
            "latitude": (-90, 90),
            "longitude": (-180, 180),
        }

        for column, (minimum, maximum) in bounds.items():
            values = pd.to_numeric(df[column], errors="coerce")

            invalid = values.isna() | ~values.between(minimum, maximum)

            if invalid.any():
                errors = df.loc[
                    invalid, ["name", column]
                ].to_string(index=False)

                raise ValueError(
                    f"Invalid {column} coordinates:\n{errors}"
                )

            df[column] = values
