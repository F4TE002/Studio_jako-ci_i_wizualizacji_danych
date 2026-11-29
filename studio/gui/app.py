"""Główne okno aplikacji (Lab. 8).

Uruchomienie::

    python -m studio.gui                      # puste okno, plik wybierany przyciskiem
    python -m studio.gui data/raw/plik.csv    # od razu wczytuje wskazany plik

Zasady:
* stan trzyma wyłącznie ``AppController`` przekazany do okna (brak zmiennych globalnych),
* każda akcja użytkownika idzie przez :meth:`MainWindow.run`, które zamienia przewidziane
  błędy na komunikat — błędny plik czy zły parametr nigdy nie zamykają aplikacji,
* po każdej zmianie zbioru kontroler powiadamia okno, a okno odświeża wszystkie zakładki.
"""

from __future__ import annotations

import sys
import tkinter as tk
import traceback
from pathlib import Path
from tkinter import filedialog, ttk
from typing import Callable, TypeVar

from studio.correlation import CorrelationError
from studio.gui.controller import (
    ENCODING_CHOICES,
    SEPARATOR_CHOICES,
    AppController,
    Change,
    LoadOptions,
    NoDataError,
)
from studio.gui.tabs import ChartTab, CleaningTab, DataTab, ProfileTab
from studio.gui.widgets import LabeledChoice, MessageBoxNotifier, Notifier
from studio.loading import CsvLoadError
from studio.session import IntegrityError

T = TypeVar("T")
APP_TITLE = "Studio jakości i wizualizacji danych"
# Błędy przewidziane — pokazywane jako komunikat. ValueError obejmuje m.in. ParameterError,
# CleaningError, RuleError, ConfigError i ChartError (wszystkie po nim dziedziczą).
EXPECTED_ERRORS: tuple[type[BaseException], ...] = (
    CsvLoadError, NoDataError, IntegrityError, CorrelationError, ValueError, OSError,
)
ERROR_TITLES = {
    CsvLoadError: "Nie można wczytać pliku",
    NoDataError: "Brak danych",
    OSError: "Błąd pliku",
}


def _error_title(exc: BaseException) -> str:
    for kind, title in ERROR_TITLES.items():
        if isinstance(exc, kind):
            return title
    return "Niepoprawne parametry"


class MainWindow(ttk.Frame):
    def __init__(self, master: tk.Tk, controller: AppController, notifier: Notifier | None = None) -> None:
        super().__init__(master)
        self.controller = controller
        self.notifier: Notifier = notifier or MessageBoxNotifier(master)
        master.title(APP_TITLE)
        master.report_callback_exception = self._unexpected_error  # ostatnia linia obrony

        self._build_toolbar()
        self._build_statusbar()  # pakowany przed zakładkami, żeby nigdy nie wypadł poza okno
        self.notebook = ttk.Notebook(self)
        self.notebook.pack(fill="both", expand=True, padx=8)
        self.data_tab = DataTab(self.notebook, controller)
        self.profile_tab = ProfileTab(self.notebook, controller)
        self.cleaning_tab = CleaningTab(self.notebook, controller, self)
        self.chart_tab = ChartTab(self.notebook, controller, self)
        for tab, title in (
            (self.data_tab, "Dane"),
            (self.profile_tab, "Profil"),
            (self.cleaning_tab, "Czyszczenie"),
            (self.chart_tab, "Wykres"),
        ):
            self.notebook.add(tab, text=f"  {title}  ")

        controller.subscribe(self._on_change)
        self.refresh_all()

    # ---------------------------------------------------------------- budowa

    def _build_toolbar(self) -> None:
        bar = ttk.Frame(self, padding=8)
        bar.pack(fill="x")
        ttk.Button(bar, text="Otwórz CSV…", command=self.choose_file).pack(side="left")
        ttk.Label(bar, text="Separator:").pack(side="left", padx=(16, 4))
        self.separator = LabeledChoice(bar, {v: k for k, v in SEPARATOR_CHOICES.items()}, width=14)
        self.separator.pack(side="left")
        ttk.Label(bar, text="Kodowanie:").pack(side="left", padx=(12, 4))
        self.encoding = LabeledChoice(bar, {v: k for k, v in ENCODING_CHOICES.items()}, width=14)
        self.encoding.pack(side="left")
        self.skip_bad_lines = tk.BooleanVar(self, value=False)
        ttk.Checkbutton(bar, text="Pomijaj wadliwe wiersze", variable=self.skip_bad_lines).pack(side="left", padx=12)
        self.reset_button = ttk.Button(bar, text="Reset do danych surowych", command=self.reset)
        self.reset_button.pack(side="right")

    def _build_statusbar(self) -> None:
        bar = ttk.Frame(self, padding=(8, 4))
        bar.pack(side="bottom", fill="x")
        self.status = ttk.Label(bar, text="")
        self.status.pack(side="left")
        self.message = ttk.Label(bar, text="", foreground="#1c5cab")
        self.message.pack(side="right")

    # ---------------------------------------------------------- obsługa akcji

    def run(self, action: Callable[[], T], done: Callable[[T], str] | None = None) -> T | None:
        """Wykonuje akcję; przewidziany błąd → okno z komunikatem, aplikacja działa dalej."""
        top = self.winfo_toplevel()
        top.configure(cursor="watch")
        top.update_idletasks()
        try:
            result = action()
        except EXPECTED_ERRORS as exc:
            self.message.configure(text="")
            self.notifier.error(_error_title(exc), str(exc))
            return None
        finally:
            top.configure(cursor="")
        if done is not None:
            self.message.configure(text=done(result))
        return result

    def _unexpected_error(self, exc_type, exc, tb) -> None:
        traceback.print_exception(exc_type, exc, tb)
        self.notifier.error(
            "Nieoczekiwany błąd",
            f"{exc_type.__name__}: {exc}\n\nAplikacja działa dalej. Jeśli błąd się powtarza, "
            "użyj „Reset do danych surowych” albo wczytaj plik ponownie.",
        )

    # ----------------------------------------------------------------- akcje

    def load_options(self) -> LoadOptions:
        return LoadOptions(
            separator=self.separator.value or None,
            encoding=self.encoding.value or None,
            skip_bad_lines=self.skip_bad_lines.get(),
        )

    def choose_file(self) -> None:
        initial = Path("data/raw")
        path = filedialog.askopenfilename(
            parent=self,
            title="Wybierz plik CSV",
            initialdir=initial if initial.is_dir() else Path.cwd(),
            filetypes=[("Pliki CSV", "*.csv"), ("Pliki tekstowe", "*.txt"), ("Wszystkie pliki", "*.*")],
        )
        if path:
            self.open_path(path)

    def open_path(self, path: str | Path) -> bool:
        info = self.run(
            lambda: self.controller.load_csv(path, self.load_options()),
            lambda i: f"Wczytano {i.path.name} (separator: {i.separator_name}, kodowanie: {i.encoding})",
        )
        if info is None:
            return False
        if info.skipped_bad_lines:
            self.notifier.info(
                "Pominięto wadliwe wiersze",
                f"Pominięto {info.skipped_bad_lines} wierszy z niepoprawną liczbą pól.",
            )
        self.notebook.select(self.profile_tab)
        return True

    def reset(self) -> None:
        self.run(self.controller.reset, lambda _: "Przywrócono dane surowe — dziennik zachowuje historię.")

    # ------------------------------------------------------------ odświeżanie

    def _on_change(self, change: Change) -> None:
        self.refresh_all()

    def refresh_all(self) -> None:
        for tab in (self.data_tab, self.profile_tab, self.cleaning_tab, self.chart_tab):
            tab.refresh()
        self.status.configure(text=self.controller.status_text())
        self.reset_button.configure(state="normal" if self.controller.has_data else "disabled")


def _enable_high_dpi() -> None:
    """Ostre czcionki na ekranach z powiększeniem (Windows); na innych systemach nic nie robi."""
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    _enable_high_dpi()
    root = tk.Tk()
    root.geometry("1280x800")
    root.minsize(1000, 640)
    window = MainWindow(root, AppController())
    window.pack(fill="both", expand=True)
    if args:
        root.after(100, lambda: window.open_path(args[0]))
    root.mainloop()
    return 0
