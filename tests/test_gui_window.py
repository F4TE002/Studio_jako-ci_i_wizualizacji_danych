"""Test dymny okna Tkinter: błędny plik nie zamyka aplikacji, kontrolki odświeżają się po
zmianie zbioru, niepoprawny wykres jest blokowany z komunikatem.

Test jest pomijany, gdy w środowisku nie ma ekranu (np. serwer CI bez X11)."""

from __future__ import annotations

import tkinter as tk

import pytest

from studio.gui.app import MainWindow
from studio.gui.controller import AppController

from .conftest import CONFIG_PATH


class RecordingNotifier:
    def __init__(self) -> None:
        self.errors: list[tuple[str, str]] = []
        self.infos: list[tuple[str, str]] = []

    def error(self, title: str, message: str) -> None:
        self.errors.append((title, message))

    def info(self, title: str, message: str) -> None:
        self.infos.append((title, message))


@pytest.fixture(scope="module")
def root():
    # Jeden interpreter Tcl na moduł: wielokrotne tk.Tk() w jednym procesie bywa na Windows zawodne.
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        pytest.skip(f"Brak środowiska graficznego dla Tkinter: {exc}")
    root.withdraw()
    yield root
    root.destroy()


@pytest.fixture
def window(root):
    notifier = RecordingNotifier()
    win = MainWindow(root, AppController(cleaning_config=CONFIG_PATH), notifier)
    win.pack(fill="both", expand=True)
    root.update_idletasks()
    yield win, notifier
    win.destroy()  # każdy test dostaje nowe okno i nowy kontroler


def test_bad_file_shows_message_and_window_survives(window, test_data):
    win, notifier = window
    assert win.open_path(test_data / "bad_line.csv") is False
    assert notifier.errors[-1][0] == "Nie można wczytać pliku"
    assert "Wadliwy wiersz" in notifier.errors[-1][1]
    assert win.winfo_exists()
    assert win.open_path(test_data / "comma.csv") is True  # aplikacja nadal działa


def test_controls_refresh_after_dataset_change(window, test_data):
    win, _ = window
    win.open_path(test_data / "comma.csv")
    assert win.cleaning_tab.range_column["values"] == ("id", "price", "area")
    assert "4 rekordów" in win.status.cget("text")
    assert win.profile_tab.values["rows"].cget("text") == "4"

    win.open_path(test_data / "cp1250.csv")
    assert win.cleaning_tab.range_column["values"] == ("id", "cena")
    assert win.cleaning_tab.range_column.value == "id"  # poprzedni wybór zniknął → pierwsza kolumna
    assert win.profile_tab.values["columns"].cget("text") == "3"


def test_invalid_chart_is_blocked_with_message(window, test_data):
    win, notifier = window
    win.open_path(test_data / "comma.csv")
    tab = win.chart_tab
    tab.kind.select("scatter")
    tab.refresh()
    tab.x.variable.set("price")
    tab.y.variable.set("price")  # ta sama kolumna na obu osiach
    tab._check()
    assert "różnymi kolumnami" in notifier.errors[-1][1]
    assert "zablokowany" in tab.result.cget("text")

    tab.y.variable.set("area")
    tab._check()
    assert "poprawne" in tab.result.cget("text")


def test_operation_updates_log_and_reset(window, test_data):
    win, _ = window
    win.open_path(test_data / "quality_problems.csv")
    win.cleaning_tab._drop_duplicates()
    assert len(win.cleaning_tab.log_table.tree.get_children()) == 1
    win.reset()
    assert len(win.cleaning_tab.log_table.tree.get_children()) == 2
    assert "Przywrócono" in win.message.cget("text")


def test_unexpected_error_is_reported_not_fatal(window):
    win, notifier = window
    try:
        raise KeyError("test")
    except KeyError as exc:
        win.winfo_toplevel().report_callback_exception(type(exc), exc, exc.__traceback__)
    assert notifier.errors[-1][0] == "Nieoczekiwany błąd"
    assert win.winfo_exists()


# ------------------------------------------------- wykres w oknie i eksport


def _draw_histogram(win, column: str = "price") -> None:
    tab = win.chart_tab
    tab.kind.select("histogram")
    tab.refresh()
    tab.x.variable.set(column)
    tab.draw()


def _canvas_widgets(tab) -> list:
    return [w for w in tab.preview.winfo_children() if isinstance(w, tk.Canvas)]


def test_chart_is_embedded_and_previous_canvas_removed(window, test_data):
    win, notifier = window
    win.open_path(test_data / "comma.csv")
    tab = win.chart_tab
    assert str(tab.save_button.cget("state")) == "disabled"  # nic jeszcze nie narysowano

    _draw_histogram(win, "price")
    first = tab.canvas.get_tk_widget()
    assert tab.figure.axes and str(tab.save_button.cget("state")) == "normal"

    _draw_histogram(win, "area")  # drugi wykres zastępuje pierwszy
    assert not first.winfo_exists()
    assert len(_canvas_widgets(tab)) == 1
    assert tab.spec.x == "area"
    assert not notifier.errors


def test_invalid_chart_keeps_previous_preview(window, test_data):
    win, notifier = window
    win.open_path(test_data / "comma.csv")
    _draw_histogram(win, "price")
    shown = win.chart_tab.figure
    win.chart_tab.x.variable.set("")  # brak wyboru kolumny
    win.chart_tab.draw()
    assert notifier.errors[-1][0] == "Niepoprawne parametry"
    assert win.chart_tab.figure is shown  # poprzedni wykres zostaje


def test_chart_follows_data_changes(window, test_data):
    win, _ = window
    win.open_path(test_data / "quality_problems.csv")
    win.cleaning_tab._run_pipeline()
    _draw_histogram(win, "price")
    before = win.chart_tab.figure
    win.controller.drop_duplicates()  # zmiana danych → wykres rysowany ponownie
    assert win.chart_tab.figure is not before and win.chart_tab.canvas is not None
    assert "odświeżony" in win.chart_tab.result.cget("text")

    win.open_path(test_data / "comma.csv")  # inny plik → podgląd wyczyszczony
    assert win.chart_tab.canvas is None and win.chart_tab.spec is None


def test_save_from_window_and_write_error(window, test_data, tmp_path):
    win, notifier = window
    win.open_path(test_data / "comma.csv")
    win.chart_tab.save_chart(str(tmp_path / "w.png"))
    assert notifier.errors[-1][1].startswith("Najpierw narysuj wykres")

    _draw_histogram(win, "price")
    for suffix in (".png", ".svg"):
        assert win.chart_tab.save_chart(str(tmp_path / f"w{suffix}")) is not None
    assert win.save_csv(tmp_path / "cleaned.csv") and "ponownym odczytem" in win.message.cget("text")
    assert win.save_report(tmp_path / "raport.md")

    (tmp_path / "zajety.csv").mkdir()
    assert win.save_csv(tmp_path / "zajety.csv") is False
    assert notifier.errors[-1][0] == "Błąd pliku"
    assert win.winfo_exists()
