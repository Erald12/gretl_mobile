"""Data entry, export and import."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "app"))

import numpy as np
import pandas as pd
import pytest

from core import data_io


def test_build_dataset_by_entry():
    d = data_io.add_column(None, "gdp")
    d = data_io.add_column(d, "cons")
    d = data_io.append_row(d, {"gdp": "100", "cons": "70.5"})
    d = data_io.append_row(d, {"gdp": "102.5", "cons": ""})
    assert list(d.columns) == ["gdp", "cons"]
    assert d["gdp"].tolist() == [100.0, 102.5]
    assert d["cons"].iloc[0] == 70.5 and np.isnan(d["cons"].iloc[1])
    assert (d.dtypes == float).all()


def test_new_column_on_existing_data_is_missing():
    d = data_io.append_row(data_io.add_column(None, "a"), {"a": "1"})
    d = data_io.add_column(d, "b")
    assert d["b"].isna().all() and len(d) == 1


@pytest.mark.parametrize("name", ["", "1x", "a b", "const"])
def test_bad_variable_names(name):
    with pytest.raises(ValueError):
        data_io.add_column(None, name)


def test_duplicate_variable():
    d = data_io.add_column(None, "a")
    with pytest.raises(ValueError, match="already exists"):
        data_io.add_column(d, "a")


@pytest.mark.parametrize("text", ["abc", "1,5", "nan", "inf"])
def test_bad_numbers_name_the_variable(text):
    d = data_io.add_column(None, "a")
    with pytest.raises(ValueError, match="variable a"):
        data_io.append_row(d, {"a": text})


def test_empty_row_rejected():
    d = data_io.add_column(None, "a")
    with pytest.raises(ValueError, match="at least one"):
        data_io.append_row(d, {"a": "  "})


def test_negative_and_exponent_numbers():
    d = data_io.append_row(data_io.add_column(None, "a"), {"a": "-1.5e2"})
    assert d["a"].iloc[0] == -150.0


def test_drop_last_row():
    d = data_io.add_column(None, "a")
    with pytest.raises(ValueError):
        data_io.drop_last_row(d)
    for v in "123":
        d = data_io.append_row(d, {"a": v})
    assert data_io.drop_last_row(d)["a"].tolist() == [1.0, 2.0]


def test_text_round_trip_keeps_missing_values():
    d = data_io.add_column(data_io.add_column(None, "x"), "y")
    d = data_io.append_row(d, {"x": "1", "y": "2"})
    d = data_io.append_row(d, {"x": "3", "y": ""})
    back = data_io.load_csv_text(data_io.to_csv_text(d))
    pd.testing.assert_frame_equal(back, d)


def test_file_round_trip(tmp_path):
    d = data_io.load_sample()
    path = data_io.export_csv(d, tmp_path, "my data.csv")
    assert path == tmp_path / "my_data.csv"
    pd.testing.assert_frame_equal(data_io.load_csv(path), d)


def test_export_needs_rows():
    with pytest.raises(ValueError, match="no data"):
        data_io.to_csv_text(data_io.add_column(None, "a"))


@pytest.mark.parametrize("given, expected", [
    ("data", "data.csv"), ("DATA.CSV", "DATA.CSV"), ("../../etc/x", "x.csv"),
    ("a\\b\\c.csv", "c.csv"), ("my file!.csv", "my_file_.csv")])
def test_safe_filename(given, expected):
    assert data_io.safe_filename(given) == expected


def test_safe_filename_rejects_blank():
    with pytest.raises(ValueError):
        data_io.safe_filename("  /  ")


def test_import_text_errors():
    for bad in ["", "   ", "hello"]:
        with pytest.raises(ValueError):
            data_io.load_csv_text(bad)
