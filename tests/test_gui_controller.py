"""Kontroler GUI (bez Tkinter): stan sesji, błędne pliki, odświeżanie list, parametry."""

from __future__ import annotations

import pytest

from studio.gui.controller import (
    AppController,
    Change,
    LoadOptions,
    NoDataError,
    ParameterError,
    parse_float,
    parse_int,
)
from studio.loading import CsvLoadError

from .conftest import CONFIG_PATH


@pytest.fixture
def controller() -> AppController:
    return AppController(cleaning_config=CONFIG_PATH)


@pytest.fixture
def events(controller) -> list[Change]:
    received: list[Change] = []
    controller.subscribe(received.append)
    return received


def test_load_notifies_and_exposes_profile(controller, events, test_data):
    info = controller.load_csv(test_data / "comma.csv")
    assert info.columns == 5
    assert events == [Change.LOADED]
    assert controller.profile().rows == 4
    assert "comma.csv: 4 rekordów × 5 kolumn" in controller.status_text()


def test_bad_file_keeps_previous_session(controller, events, test_data):
    controller.load_csv(test_data / "comma.csv")
    previous = controller.session
    with pytest.raises(CsvLoadError):
        controller.load_csv(test_data / "bad_line.csv")
    assert controller.session is previous  # stan nienaruszony
    assert events == [Change.LOADED]  # brak powiadomienia o nieudanym wczytaniu


def test_load_options_are_used(controller, test_data):
    with pytest.raises(CsvLoadError):
        controller.load_csv(test_data / "bad_line.csv")
    info = controller.load_csv(test_data / "bad_line.csv", LoadOptions(skip_bad_lines=True))
    assert info.skipped_bad_lines == 1


def test_operations_without_data_give_clear_message(controller):
    assert not controller.has_data
    assert controller.chart_columns("histogram", "x") == []
    assert controller.numeric_columns() == []
    with pytest.raises(NoDataError, match="Najpierw wczytaj"):
        controller.drop_duplicates()


def test_column_lists_refresh_after_dataset_change(controller, test_data):
    controller.load_csv(test_data / "comma.csv")
    assert controller.chart_columns("histogram", "x") == ["id", "price", "area"]
    # przy 4 rekordach każda kolumna ma ≤ 20 wartości, więc każda może być kategorią
    assert controller.chart_columns("bar", "x") == ["id", "city", "price", "area", "category"]
    controller.load_csv(test_data / "cp1250.csv")
    assert controller.chart_columns("histogram", "x") == ["id", "cena"]
    assert controller.chart_columns("scatter", "hue") == ["id", "miasto", "cena"]  # ≤ 3 wartości każda


def test_operations_log_changes_and_reset_restores(controller, events, test_data):
    controller.load_csv(test_data / "quality_problems.csv")
    record = controller.drop_duplicates()
    assert record.rows_affected == 1
    controller.coerce_numeric("price")
    controller.fill_missing("price", "median")
    assert controller.frame()["price"].isna().sum() == 0
    controller.reset()
    assert len(controller.frame()) == len(controller.frame(raw=True))
    assert events == [Change.LOADED, Change.MODIFIED, Change.MODIFIED, Change.MODIFIED, Change.RESET]


def test_range_check_does_not_modify_data(controller, test_data):
    controller.load_csv(test_data / "comma.csv")
    before = controller.frame().copy()
    assert controller.count_range_violations("area", "40", "60") == 2  # 39 i 61
    assert controller.frame().equals(before)
    controller.apply_range("area", "40", "60", "flag")
    assert controller.frame()["area_out_of_range"].sum() == 2


@pytest.mark.parametrize(
    "call, message",
    [
        (lambda c: c.apply_range("area", "10", "1", "set_nan"), "min"),
        (lambda c: c.apply_range("area", "abc", "", "set_nan"), "musi być liczbą"),
        (lambda c: c.apply_range("area", "", "", "set_nan"), "min lub max"),
        (lambda c: c.apply_range("", "1", "", "set_nan"), "Nie wybrano"),
        (lambda c: c.fill_missing("price", "constant", ""), "wymaga wpisania"),
        (lambda c: c.handle_outliers("area", "-1", "flag"), "dodatni"),
        (lambda c: c.chart_spec("histogram", x="price", x_bins_text="abc"), "całkowitą"),
        (lambda c: c.chart_spec("histogram", x="price", trim_text="70"), "procentach"),
        (lambda c: c.chart_spec("", x="price"), "rodzaj wykresu"),
    ],
)
def test_invalid_parameters_are_rejected(controller, test_data, call, message):
    controller.load_csv(test_data / "comma.csv")
    with pytest.raises(ParameterError, match=message):
        call(controller)


def test_chart_spec_parses_form_fields(controller, test_data):
    controller.load_csv(test_data / "comma.csv")
    spec = controller.chart_spec("bar", x="price", y="area", agg="mean", x_bins_text="2", trim_text="")
    assert (spec.kind, spec.x, spec.y, spec.x_bins, spec.trim_quantile) == ("bar", "price", "area", 2, None)
    assert controller.chart_spec("histogram", x="price", trim_text="1").trim_quantile == pytest.approx(0.01)
    assert controller.build_chart(spec).axes  # parametry poprawne → powstaje wykres


def test_config_pipeline_cleans_loaded_file(controller, test_data):
    controller.load_csv(test_data / "quality_problems.csv")
    result = controller.run_config_pipeline()
    assert len(result.records) > 0
    assert controller.frame().isna().sum().sum() == 0


def test_controllers_do_not_share_state(test_data):
    first, second = AppController(), AppController()
    first.load_csv(test_data / "comma.csv")
    assert first.has_data and not second.has_data


@pytest.mark.parametrize("text, expected", [("1.5", 1.5), ("0,5", 0.5), (" -3 ", -3.0), ("", None)])
def test_parse_float_accepts_decimal_comma(text, expected):
    assert parse_float(text, "x", required=False) == expected


def test_parse_int_range():
    assert parse_int("", "x", 2) is None
    assert parse_int("5", "x", 2, 20) == 5
    with pytest.raises(ParameterError, match="≥ 2"):
        parse_int("1", "x", 2, 20)


def test_text_columns_with_invalid_tokens_are_explained(controller, test_data):
    controller.load_csv(test_data / "quality_problems.csv")
    assert controller.columns_needing_conversion() == ["price"]  # „?” zamiast liczby
    assert "price" not in controller.chart_columns("scatter", "x")
    controller.coerce_numeric("price")
    assert controller.columns_needing_conversion() == []
    assert "price" in controller.chart_columns("scatter", "x")
