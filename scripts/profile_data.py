"""Profile the local Hillstrom dataset without modifying it."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd


DATA_PATH = Path(__file__).parents[1] / "data" / "raw" / "hillstrom.csv"


def main() -> None:
    frame = pd.read_csv(DATA_PATH)
    profile = {
        "rows": len(frame),
        "columns": frame.columns.tolist(),
        "dtypes": {column: str(dtype) for column, dtype in frame.dtypes.items()},
        "missing_values": frame.isna().sum().astype(int).to_dict(),
        "duplicate_rows": int(frame.duplicated().sum()),
        "unique_values": {
            column: sorted(frame[column].dropna().unique().tolist())
            for column in frame.columns
            if frame[column].nunique(dropna=True) <= 20
        },
        "numeric_ranges": {
            column: {
                "min": float(frame[column].min()),
                "max": float(frame[column].max()),
            }
            for column in frame.select_dtypes(include="number").columns
        },
    }
    if "segment" in frame.columns:
        profile["group_sizes"] = (
            frame["segment"].value_counts(dropna=False).astype(int).to_dict()
        )
    print(json.dumps(profile, indent=2))


if __name__ == "__main__":
    main()
