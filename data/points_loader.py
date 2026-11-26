import warnings

import geopandas as gpd
import pandas as pd

from data.categories import normalize_categories


class PointsLoader:
    def __init__(self, path):
        self.path = path

    def load(self):
        """Load and validate travel locations as a GeoDataFrame."""

        csv_path = f"{self.path}/locations.csv"

        df = pd.read_csv(
            csv_path,
            dtype={"date": "string", "submap": "string"},
            keep_default_na=False,
        )

        # Validate geographic coordinates
        self.validate_coordinates(df)

        # Parse and validate visit dates
        df["date"] = self.parse_dates(df)

        # Normalize submap identifiers
        df["submap"] = df["submap"].str.zfill(2)

        # Optional label position lock; legacy coordinates remain preferred positions.
        for column in ("label_latitude", "label_longitude"):
            if column in df:
                raw = df[column].astype("string").str.strip()
                values = pd.to_numeric(raw, errors="coerce")
                if (raw.ne("") & values.isna()).any():
                    raise ValueError(f"Invalid {column} coordinates.")
                df[column] = values
        if "label_locked" in df:
            raw = df["label_locked"].astype("string").str.strip().str.lower()
            if not raw.isin(["", "true", "false", "1", "0"]).all():
                raise ValueError("label_locked must be true or false.")
            df["label_locked"] = raw.isin(["true", "1"])
        else:
            df["label_locked"] = False

        # Optional destination classification
        normalize_categories(df)

        # Check for duplicate locations
        self.validate_duplicates(df)

        # Create geographic point geometries
        geometry = gpd.points_from_xy(
            df["longitude"],
            df["latitude"],
        )

        return gpd.GeoDataFrame(
            df,
            geometry=geometry,
            crs="EPSG:4326",
        )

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

    @staticmethod
    def parse_dates(df):
        """Parse visit dates and reject malformed entries."""

        dates = df["date"].astype("string").str.strip()

        # Empty dates and legacy zero values indicate unvisited sites
        dates = dates.replace({"": pd.NA, "0": pd.NA})

        parsed_dates = pd.to_datetime(
            dates,
            format="%Y%m%d",
            errors="coerce",
        )

        invalid = dates.notna() & (
            ~dates.str.fullmatch(r"\d{8}", na=False)
            | parsed_dates.isna()
        )

        if invalid.any():
            errors = df.loc[
                invalid, ["name", "date"]
            ].to_string(index=False)

            raise ValueError(
                f"Invalid visit dates. Expected YYYYMMDD:\n{errors}"
            )

        return parsed_dates

    @staticmethod
    def validate_duplicates(df):
        """Detect duplicate locations and shared coordinates."""

        location_columns = [
            "submap",
            "name",
            "latitude",
            "longitude",
            "date",
        ]

        duplicates = df.duplicated(
            subset=location_columns,
            keep=False,
        )

        if duplicates.any():
            errors = df.loc[
                duplicates, location_columns
            ].to_string(index=False)

            raise ValueError(
                f"Duplicate travel locations detected:\n{errors}"
            )

        # Identify different attractions sharing coordinates
        shared_coordinates = (
            df.groupby(["latitude", "longitude"])["name"]
            .transform("nunique")
            .gt(1)
        )

        if shared_coordinates.any():
            locations = df.loc[
                shared_coordinates,
                ["name", "latitude", "longitude"],
            ].to_string(index=False)

            warnings.warn(
                f"Multiple locations share coordinates:\n{locations}",
                UserWarning,
                stacklevel=2,
            )
