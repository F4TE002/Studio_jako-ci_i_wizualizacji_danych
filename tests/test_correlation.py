"""Korelacja: poprawne wartości, walidacja i opisy bez sugerowania przyczynowości."""

from __future__ import annotations

import pandas as pd
import pytest

from studio.charts_cli import correlation_report, parse_charts_config, problem_counts
from studio.correlation import (
    CorrelationError,
    compare_pairs,
    correlation_matrix,
    correlation_pairs,
    interpret_pair,
    strength_label,
)
from studio.pipeline import ConfigError
from studio.quality import RangeRule


@pytest.fixture
def frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "a": [1.0, 2, 3, 4, 5],
            "b": [2.0, 4, 6, 8, 10],  # b = 2a → r = 1
            "c": [5.0, 4, 3, 2, 1],  # c = 6 − a → r = −1
            "const": [1.0] * 5,
            "txt": list("vwxyz"),
        }
    )


def test_matrix_skips_constant_and_text(frame):
    matrix = correlation_matrix(frame)
    assert list(matrix.columns) == ["a", "b", "c"]
    assert matrix.loc["a", "b"] == pytest.approx(1.0)
    assert matrix.loc["a", "c"] == pytest.approx(-1.0)


def test_spearman_is_robust_to_extreme_value():
    frame = pd.DataFrame({"x": [1.0, 2, 3, 4, 5, 6], "y": [1.0, 2, 3, 4, 5, 1000]})
    assert correlation_matrix(frame, "spearman").loc["x", "y"] == pytest.approx(1.0)
    assert correlation_matrix(frame, "pearson").loc["x", "y"] < 0.7


@pytest.mark.parametrize(
    "kwargs, message",
    [
        ({"columns": ["a", "txt"]}, "nieliczbowe"),
        ({"columns": ["a", "const"]}, "co najmniej dwie"),
        ({"method": "kendall"}, "Nieznana metoda"),
    ],
)
def test_invalid_correlation_requests(frame, kwargs, message):
    with pytest.raises(CorrelationError, match=message):
        correlation_matrix(frame, **kwargs)


def test_pairs_sorted_by_strength(frame):
    frame = frame.assign(d=[1.0, 3, 2, 5, 4])
    pairs = correlation_pairs(correlation_matrix(frame))
    assert pairs["abs_r"].is_monotonic_decreasing
    assert pairs.iloc[0]["strength"] == "bardzo silna"


@pytest.mark.parametrize(
    "r, label", [(0.05, "bardzo słaba"), (-0.3, "słaba"), (0.5, "umiarkowana"), (-0.7, "silna"), (0.95, "bardzo silna")]
)
def test_strength_scale(r, label):
    assert strength_label(r) == label


@pytest.mark.parametrize("r", [0.9, -0.5, 0.05])
def test_interpretation_never_claims_causation(r):
    text = interpret_pair("MedInc", "MedHouseVal", r).lower()
    for causal in ("powoduje", "wpływa na", "skutkuje", "przyczyną", "dlatego"):
        assert causal not in text
    if abs(r) >= 0.2:
        assert "nie dowód wpływu" in text


def test_compare_pairs_reports_change():
    before = pd.DataFrame({"x": [1.0, 2, 3, 4], "y": [1.0, 2, 3, 400]})
    after = pd.DataFrame({"x": [1.0, 2, 3, 4], "y": [1.0, 2, 3, 4]})
    table = compare_pairs(correlation_matrix(before), correlation_matrix(after))
    assert table.loc[0, "r_po"] == pytest.approx(1.0)
    assert table.loc[0, "zmiana"] > 0


def test_correlation_report_contains_disclaimer(frame):
    report = correlation_report(frame, frame, ("pearson", "spearman"))
    assert "Nie dowodzi" in report
    assert "Pearsona" in report and "Spearmana" in report


def test_problem_counts_sum_missing_tokens_and_rule_violations():
    frame = pd.DataFrame({"v": ["1", None, "?", "-5", "2", "3", "4", "5"], "w": [1.0] * 8})
    counts = problem_counts(frame, ["v", "w"], [RangeRule("v", 0)])
    assert counts.to_dict() == {"v": 3, "w": 0}  # brak + '?' + wartość ujemna


def test_charts_config_validation():
    config = parse_charts_config({"charts": [{"name": "h", "kind": "histogram", "x": "a", "compare": True}]})
    assert config.charts[0].compare and config.charts[0].spec.x == "a"
    with pytest.raises(ConfigError, match="nieznane pola"):
        parse_charts_config({"charts": [{"kind": "histogram", "colour": "red"}]})
    with pytest.raises(ConfigError, match="formaty"):
        parse_charts_config({"formats": [".jpg"]})
