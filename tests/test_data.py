from io import BytesIO

import pandas as pd
import pytest

from campaignlens.data import DataValidationError, download_original_csv, load_and_validate


def csv_bytes(frame: pd.DataFrame) -> BytesIO:
    return BytesIO(frame.to_csv(index=False).encode())


def valid_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Segment": ["Mens E-Mail", "Womens E-Mail", "No E-Mail"],
            "Visit": [1, 0, 0],
            "Conversion": [0, 1, 0],
            "Spend": [0.0, 20.0, 0.0],
            "History Segment": ["A", "A", "B"],
        }
    )


def test_load_normalizes_and_profiles() -> None:
    frame, profile = load_and_validate(csv_bytes(valid_frame()))
    assert "history_segment" in frame.columns
    assert profile.row_count == 3
    assert profile.group_counts["No E-Mail"] == 1


def test_missing_required_column_is_rejected() -> None:
    with pytest.raises(DataValidationError, match="missing required"):
        load_and_validate(csv_bytes(valid_frame().drop(columns="Spend")))


def test_invalid_binary_outcome_is_rejected() -> None:
    source = valid_frame()
    source.loc[0, "Visit"] = 2
    with pytest.raises(DataValidationError, match="only non-missing 0 and 1"):
        load_and_validate(csv_bytes(source))


def test_empty_download_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    class EmptyResponse:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self) -> bytes:
            return b""

    monkeypatch.setattr("campaignlens.data.urlopen", lambda *args, **kwargs: EmptyResponse())
    with pytest.raises(DataValidationError, match="empty CSV"):
        download_original_csv()
