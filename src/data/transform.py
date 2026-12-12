"""First project (app/etl.py) ke clean aur validate functions."""
import logging

import pandas as pd
from pydantic import ValidationError

from config import POLLUTANTS
from schemas import AirQualityInput


def clean_data(frame):

    df = frame.copy()

    if df.empty:
        return df

    # Standardize city names
    df["city"] = (
        df["city"]
        .astype("string")
        .str.strip()
        .str.title()
    )

    # Convert timestamp
    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        errors="coerce"
    )

    # Ensure all pollutant columns exist
    for col in POLLUTANTS:
        if col not in df.columns:
            df[col] = float("nan")

    # Convert numeric columns
    numeric_columns = [
        "latitude",
        "longitude",
        *POLLUTANTS
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(
            df[col],
            errors="coerce"
        )

    # Remove rows without essential information
    df.dropna(
        subset=[
            "city",
            "timestamp",
            "latitude",
            "longitude"
        ],
        inplace=True
    )

    # Remove duplicate city timestamps
    df.drop_duplicates(
        subset=["city", "timestamp"],
        keep="last",
        inplace=True
    )

    # Negative pollutant values are treated as missing
    for col in POLLUTANTS:
        df.loc[df[col] < 0, col] = float("nan")

    # Arrange columns
    df = df[
        [
            "city",
            "timestamp",
            "latitude",
            "longitude",
            *POLLUTANTS
        ]
    ]

    # Sort records
    df = df.sort_values(
        ["city", "timestamp"]
    ).reset_index(drop=True)

    logging.info(
        "Cleaning completed: %d records",
        len(df)
    )

    return df


def validate_rows(df):

    valid = []
    rejected = 0

    for row in df.to_dict("records"):

        # Convert Pandas missing values into None
        row = {
            key: (
                None if pd.isna(value)
                else value
            )
            for key, value in row.items()
        }

        try:

            validated_record = (
                AirQualityInput
                .model_validate(row)
                .model_dump()
            )

            valid.append(validated_record)

        except (
            ValidationError,
            ValueError,
            TypeError
        ):

            rejected += 1

    logging.info(
        "Validation completed: %d valid, %d rejected",
        len(valid),
        rejected
    )

    return valid, rejected
