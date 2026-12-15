"""Contains functions for testing code from analysis_tools.py"""
import numpy as np
import pandas as pd
import pytest

from analysis_tools import get_station_msl_data_frame, convert_to_datetime, calculate_anomaly, feet_to_meters

def test_get_station_msl_data_frame_invalid_id():
    with pytest.raises(ValueError):
        get_station_msl_data_frame("asdf")

def test_normal_datetime():
    df = pd.DataFrame({"year": [2020], "month": [1]})

    result = convert_to_datetime(df)

    assert result.iloc[0] == pd.Timestamp("2020-01-01")


def test_invalid_datetime():
    df = pd.DataFrame({"year": [2020], "month": [13]})

    with pytest.raises(ValueError):
        convert_to_datetime(df)


def test_vectorized_datetime():
    df = pd.DataFrame({
        "year": [2020, 2021, 2022],
        "month": [1, 6, 12]
    })

    expected = pd.Series(pd.to_datetime([
        "2020-01-01", "2021-06-01", "2022-12-01"
    ]))

    pd.testing.assert_series_equal(
        convert_to_datetime(df), expected
    )

def test_anomaly_normal():
    assert calculate_anomaly(1,3) == -2

def test_anomaly_invalid():
    with pytest.raises(TypeError):
        calculate_anomaly("asdf", 3)

def test_anomaly_vectorized():
    arr = np.array([1,2,3,4,5])
    baseline = 1

    ret = calculate_anomaly(arr, baseline)
    actual = np.array([0,1,2,3,4])

    np.testing.assert_allclose(ret, actual)

def test_conversion_normal():
    assert feet_to_meters(1) == 0.3048

def test_conversion_invalid():
    with pytest.raises(TypeError):
        feet_to_meters("asdf")

def test_conversion_vectorized():
    arr = np.array([1,2,3])
    ret = feet_to_meters(arr)
    actual = arr * 0.3048
    np.testing.assert_allclose(ret, actual)