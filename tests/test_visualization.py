"""Wykresy: walidacja typów kolumn, blokowanie niepoprawnych wykresów, opisy, eksport."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from matplotlib.figure import Figure

from studio import visualization as viz
from studio.visualization import ChartError, ChartSpec


@pytest.fixture
def frame() -> pd.DataFrame:
    rng = np.random.default_rng(0)
    n = 60
    income = rng.uniform(1, 10, n)
    return pd.DataFrame(
        {
            "income": income,
            "value": income * 2 + rng.normal(0, 0.5, n),
            "age": rng.integers(1, 50, n).astype(float),
            "constant": 7.0,
            "city": rng.choice(["A", "B", "C"], n),
            "zone": rng.choice(list("ABCDEFGH"), n),
            "flag": rng.random(n) > 0.8,
            "text_num": ["1", "2", "3", "4", "?"] * 12,
        }
    )


def _texts(fig: Figure) -> tuple[str, str, str]:
    ax = fig.axes[0]
    return ax.get_title(loc="left"), ax.get_xlabel(), ax.get_ylabel()


# ------------------------------------------------------------ cztery typy wykresów


@pytest.mark.parametrize(
    "spec",
    [
        ChartSpec("histogram", x="income"),
        ChartSpec("scatter", x="income", y="value"),
        ChartSpec("scatter", x="income", y="value", hue="city"),
        ChartSpec("box", y="value"),
        ChartSpec("box", x="city", y="value"),
        ChartSpec("box", x="income", y="value", x_bins=4),
        ChartSpec("bar", x="city"),
        ChartSpec("bar", x="income", y="value", agg="mean", x_bins=3),
    ],
)
def test_valid_specs_produce_titled_figure(frame, spec):
    fig = viz.build_chart(frame, spec)
    title, xlabel, ylabel = _texts(fig)
    assert isinstance(fig, Figure)
    assert title and ylabel
    if spec.kind != "box" or spec.x:
        assert xlabel


def test_chart_does_not_modify_data(frame):
    copy = frame.copy()
    viz.build_chart(frame, ChartSpec("bar", x="income", y="value", agg="mean", x_bins=3))
    viz.comparison_figure(frame, frame, ChartSpec("histogram", x="income", trim_quantile=0.05))
    pd.testing.assert_frame_equal(frame, copy)


def test_comparison_has_before_and_after_panels(frame):
    fig = viz.comparison_figure(frame, frame, ChartSpec("scatter", x="income", y="value"))
    titles = [ax.get_title(loc="left") for ax in fig.axes]
    assert titles == ["Przed czyszczeniem", "Po czyszczeniu"]


# ------------------------------------------------------------- walidacja typów


@pytest.mark.parametrize(
    "spec, message",
    [
        (ChartSpec("histogram", x="city"), "nie jest liczbowa"),
        (ChartSpec("histogram", x="constant"), "stała"),
        (ChartSpec("histogram", x="text_num"), "nieliczbowe wpisy"),
        (ChartSpec("histogram", x="ghost"), "nie istnieje"),
        (ChartSpec("histogram"), "wymaga wybrania kolumny: X"),
        (ChartSpec("scatter", x="income"), "wymaga wybrania kolumny: Y"),
        (ChartSpec("scatter", x="income", y="income"), "różnymi kolumnami"),
        (ChartSpec("scatter", x="income", y="value", hue="zone"), "najwyżej 3"),
        (ChartSpec("box", y="city"), "nie jest liczbowa"),
        (ChartSpec("bar", x="income"), "przedziały"),
        (ChartSpec("bar", x="city", agg="mean"), "wymaga wskazania kolumny liczbowej Y"),
        (ChartSpec("bar", x="city", y="value", agg="mode"), "Nieznana agregacja"),  # type: ignore[arg-type]
        (ChartSpec("bar", x="city", x_bins=3), "wymaga kolumny liczbowej"),
        (ChartSpec("histogram", x="income", trim_quantile=0.7), "przedziale"),
        (ChartSpec("pie", x="city"), "Nieznany rodzaj"),  # type: ignore[arg-type]
    ],
)
def test_invalid_charts_are_blocked_with_message(frame, spec, message):
    with pytest.raises(ChartError, match=message):
        viz.build_chart(frame, spec)


def test_single_category_bar_is_blocked():
    frame = pd.DataFrame({"c": ["X"] * 5})
    with pytest.raises(ChartError, match="jedną kategorię"):
        viz.build_chart(frame, ChartSpec("bar", x="c"))


def test_valid_columns_for_gui_lists(frame):
    assert viz.valid_columns(frame, "histogram", "x") == ["income", "value", "age"]
    assert viz.valid_columns(frame, "scatter", "hue") == ["city", "flag"]
    assert "constant" not in viz.valid_columns(frame, "box", "y")


# ---------------------------------------------------------------- dane wykresów


def test_bar_values_mean_per_category():
    frame = pd.DataFrame({"cat": ["a", "a", "b", "b", "b"], "v": [1.0, 3.0, 10.0, 20.0, None]})
    values = viz.bar_values(frame, ChartSpec("bar", x="cat", y="v", agg="mean"))
    assert values.to_dict() == {"a": 2.0, "b": 15.0}


def test_bar_values_count_and_bins():
    frame = pd.DataFrame({"x": [1.0, 2, 3, 4, 5, 6, 7, 8]})
    counts = viz.bar_values(frame, ChartSpec("bar", x="x", x_bins=2))
    assert counts.tolist() == [4, 4]
    assert counts.index.tolist() == ["1–4.5", "4.5–8"]


def test_trim_hides_and_reports_extremes(frame):
    frame = frame.copy()
    frame.loc[0, "income"] = 10_000.0
    fig = viz.build_chart(frame, ChartSpec("histogram", x="income", trim_quantile=0.02))
    subtitle = fig.axes[0].texts[0].get_text()
    assert "poza widokiem" in subtitle


def test_numeric_view_converts_only_numeric_like_text(frame):
    view = viz.as_numeric_view(frame)
    assert view["text_num"].isna().sum() == 12
    assert view["city"].equals(frame["city"])


# --------------------------------------------------------------------- eksport


@pytest.mark.parametrize("suffix, magic", [(".png", b"\x89PNG"), (".pdf", b"%PDF"), (".svg", b"<?xml")])
def test_export_formats_can_be_reopened(frame, tmp_path, suffix, magic):
    fig = viz.build_chart(frame, ChartSpec("histogram", x="income"))
    path = viz.save_figure(fig, tmp_path / f"wykres{suffix}")
    assert path.read_bytes().startswith(magic)


def test_export_rejects_unknown_format(frame, tmp_path):
    fig = viz.build_chart(frame, ChartSpec("histogram", x="income"))
    with pytest.raises(ChartError, match="Nieobsługiwany format"):
        viz.save_figure(fig, tmp_path / "wykres.jpg")


def test_quality_and_correlation_figures(frame):
    before = pd.Series({"income": 5, "value": 3})
    after = pd.Series({"income": 0, "value": 0})
    assert isinstance(viz.quality_comparison_figure(before, after, "t", "y"), Figure)
    assert isinstance(viz.correlation_heatmap(frame), Figure)
    assert len(viz.correlation_comparison_figure(frame, frame, "spearman").axes) == 3
