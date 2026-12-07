"""Główne okno aplikacji.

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
        self.report_button = ttk.Button(bar, text="Zapisz raport…", command=self.save_report)
        self.report_button.pack(side="right", padx=(0, 6))
        self.csv_button = ttk.Button(bar, text="Zapisz CSV…", command=self.save_csv)
        self.csv_button.pack(side="right", padx=(0, 6))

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

    # ----------------------------------------------------------------- eksport

    def _ask_save_path(self, title: str, initialfile: str, filetypes: list[tuple[str, str]]) -> str:
        initial = Path("output")
        return filedialog.asksaveasfilename(
            parent=self,
            title=title,
            initialdir=initial if initial.is_dir() else Path.cwd(),
            initialfile=initialfile,
            defaultextension=Path(initialfile).suffix,
            filetypes=filetypes,
        )

    def save_csv(self, path: str | Path | None = None) -> bool:
        """Zapis bieżących (oczyszczonych) danych; plik jest od razu wczytywany ponownie do kontroli."""
        if path is None:
            path = self._ask_save_path("Zapisz oczyszczone dane", "cleaned.csv", [("Pliki CSV", "*.csv")])
            if not path:
                return False  # anulowano
        result = self.run(
            lambda: self.controller.export_cleaned_csv(path),
            lambda r: f"Zapisano {r.path.name}: {r.rows} rekordów × {r.columns} kolumn (sprawdzono ponownym odczytem)",
        )
        return result is not None

    def save_report(self, path: str | Path | None = None) -> bool:
        """Raport zmian (.md) albo sam dziennik operacji (.csv)."""
        if path is None:
            path = self._ask_save_path(
                "Zapisz raport zmian",
                "raport_zmian.md",
                [("Raport Markdown", "*.md"), ("Dziennik operacji CSV", "*.csv")],
            )
            if not path:
                return False
        result = self.run(lambda: self.controller.export_report(path), lambda p: f"Zapisano raport: {p.name}")
        return result is not None

    # ------------------------------------------------------------ odświeżanie

    def _on_change(self, change: Change) -> None:
        self.refresh_all()
        self.chart_tab.data_changed(new_file=change is Change.LOADED)

    def refresh_all(self) -> None:
        for tab in (self.data_tab, self.profile_tab, self.cleaning_tab, self.chart_tab):
            tab.refresh()
        self.status.configure(text=self.controller.status_text())
        state = "normal" if self.controller.has_data else "disabled"
        for button in (self.reset_button, self.csv_button, self.report_button):
            button.configure(state=state)


def _enable_high_dpi() -> None:
    """Ostre czcionki na ekranach z powiększeniem (Windows); na innych systemach nic nie robi."""
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass


def _fit_window(root: tk.Tk, width: int = 1280, height: int = 800) -> None:
    """Rozmiar okna z uwzględnieniem skalowania ekranu (np. 150% w Windows). Gdy okno nie
    zmieściłoby się na ekranie, aplikacja startuje zmaksymalizowana."""
    scale = max(1.0, float(root.tk.call("tk", "scaling")) / (96 / 72))
    screen_w, screen_h = root.winfo_screenwidth(), root.winfo_screenheight()
    width, height = int(width * scale), int(height * scale)
    root.minsize(min(int(1000 * scale), screen_w - 40), min(int(640 * scale), screen_h - 120))
    if width > screen_w * 0.95 or height > screen_h * 0.88:
        root.geometry(f"{screen_w - 40}x{screen_h - 120}+10+10")
        if sys.platform == "win32":
            root.state("zoomed")
    else:
        root.geometry(f"{width}x{height}")


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    _enable_high_dpi()
    root = tk.Tk()
    _fit_window(root)
    window = MainWindow(root, AppController())
    window.pack(fill="both", expand=True)
    if args:
        root.after(100, lambda: window.open_path(args[0]))
    root.mainloop()
    return 0
