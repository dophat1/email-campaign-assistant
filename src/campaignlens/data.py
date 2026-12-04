"""Load and validate the Hillstrom experiment data without altering observations."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import IO
from urllib.request import Request, urlopen

import pandas as pd

REQUIRED_COLUMNS = {"segment", "visit", "conversion", "spend"}
EXPECTED_GROUPS = {"Mens E-Mail", "Womens E-Mail", "No E-Mail"}
BINARY_COLUMNS = ("visit", "conversion")
KNOWN_ATTRIBUTES = ("history_segment", "recency", "newbie", "channel")
ORIGINAL_CSV_URL = (
    "http://www.minethatdata.com/"
    "Kevin_Hillstrom_MineThatData_E-MailAnalytics_DataMiningChallenge_2008.03.20.csv"
)


class DataValidationError(ValueError):
    """Raised when a file cannot safely be analyzed as Hillstrom data."""


def download_original_csv(url: str = ORIGINAL_CSV_URL) -> bytes:
    """Download the publisher's CSV for use in the current app session."""
    request = Request(url, headers={"User-Agent": "CampaignLens student project"})
    try:
        with urlopen(request, timeout=20) as response:
            contents = response.read()
    except Exception as exc:
        raise DataValidationError(
            "The original dataset could not be downloaded automatically. "
            "Please upload the Hillstrom CSV in the sidebar."
        ) from exc
    if not contents:
        raise DataValidationError("The publisher returned an empty CSV file.")
    return contents


@dataclass(frozen=True)
class DataProfile:
    row_count: int
    group_counts: dict[str, int]
    missing_values: dict[str, int]
    duplicate_rows: int
    outcome_ranges: dict[str, tuple[float, float]]
    column_mapping: dict[str, str]


def normalize_column_name(value: object) -> str:
    """Convert a source heading to a stable snake_case name."""
    normalized = re.sub(r"[^a-z0-9]+", "_", str(value).strip().lower()).strip("_")
    return normalized


def _validate(frame: pd.DataFrame) -> None:
    missing = REQUIRED_COLUMNS - set(frame.columns)
    if missing:
        raise DataValidationError(
            "This file is missing required column(s): " + ", ".join(sorted(missing))
            + ". Download the original Hillstrom CSV; do not use an aggregated report."
        )
    present_groups = set(frame["segment"].dropna().astype(str).unique())
    if present_groups != EXPECTED_GROUPS:
        raise DataValidationError(
            "The segment column must contain exactly Mens E-Mail, Womens E-Mail, and "
            f"No E-Mail. Found: {', '.join(sorted(present_groups)) or 'no values'}."
        )
    for column in BINARY_COLUMNS:
        values = set(pd.to_numeric(frame[column], errors="coerce").dropna().unique())
        if not values.issubset({0, 1}) or frame[column].isna().any():
            raise DataValidationError(f"{column} must contain only non-missing 0 and 1 values.")
    spend = pd.to_numeric(frame["spend"], errors="coerce")
    if spend.isna().any() or (spend < 0).any():
        raise DataValidationError("spend must contain only non-missing, nonnegative numbers.")


def load_and_validate(source: str | Path | IO[bytes]) -> tuple[pd.DataFrame, DataProfile]:
    """Read a CSV, normalize headings, validate it, and return a quality profile."""
    try:
        frame = pd.read_csv(source)
    except Exception as exc:
        raise DataValidationError(f"The CSV could not be read: {exc}") from exc
    if frame.empty:
        raise DataValidationError("The CSV contains no customer rows.")

    originals = [str(column) for column in frame.columns]
    normalized = [normalize_column_name(column) for column in originals]
    if any(not name for name in normalized) or len(set(normalized)) != len(normalized):
        raise DataValidationError("Column names become blank or duplicated after normalization.")
    mapping = dict(zip(originals, normalized))
    frame = frame.rename(columns=mapping)
    _validate(frame)

    for column in (*BINARY_COLUMNS, "spend"):
        frame[column] = pd.to_numeric(frame[column])
    ranges = {
        column: (float(frame[column].min()), float(frame[column].max()))
        for column in ("visit", "conversion", "spend")
    }
    profile = DataProfile(
        row_count=len(frame),
        group_counts={
            str(key): int(value)
            for key, value in frame["segment"].value_counts(dropna=False).items()
        },
        missing_values={key: int(value) for key, value in frame.isna().sum().items()},
        duplicate_rows=int(frame.duplicated().sum()),
        outcome_ranges=ranges,
        column_mapping=mapping,
    )
    return frame, profile
