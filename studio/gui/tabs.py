"""Zakładki głównego okna. Każda ma metodę ``refresh()``, wywoływaną po każdej zmianie zbioru."""

from __future__ import annotations

import tkinter as tk
from pathlib import Path
from types import SimpleNamespace
from tkinter import filedialog, ttk
from typing import Any, Callable, Protocol, TypeVar

import pandas as pd
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

from studio.gui.controller import (
    MISSING_LABELS,
    OUTLIER_ACTION_LABELS,
    RANGE_ACTION_LABELS,
    AppController,
    ParameterError,
)
from studio.gui.widgets import ChoiceBox, DataTable, LabeledChoice, labeled_entry
from studio.visualization import AGG_NAMES, CHART_NAMES, ChartSpec

T = TypeVar("T")
PREVIEW_ROWS = 200
PAD = {"padx": 6, "pady": 4}


class ActionRunner(Protocol):
    """Wykonuje akcję użytkownika z obsługą błędów (błąd = komunikat, aplikacja działa dalej)."""

    def run(self, action: Callable[[], T], done: Callable[[T], str] | None = None) -> T | None: ...


# ------------------------------------------------------------------------ dane


class DataTab(ttk.Frame):
    def __init__(self, master: tk.Misc, controller: AppController) -> None:
        super().__init__(master, padding=8)
        self.controller = controller
        self.show_raw = tk.BooleanVar(self, value=False)
        bar = ttk.Frame(self)
        bar.pack(fill="x")
        ttk.Radiobutton(bar, text="Dane bieżące", variable=self.show_raw, value=False, command=self.refresh).pack(side="left")
        ttk.Radiobutton(bar, text="Dane surowe", variable=self.show_raw, value=True, command=self.refresh).pack(side="left", padx=8)
        self.caption = ttk.Label(bar, text="")
        self.caption.pack(side="right")
        self.table = DataTable(self, height=20)
        self.table.pack(fill="both", expand=True, pady=(6, 0))

    def refresh(self) -> None:
        if not self.controller.has_data:
            self.table.clear()
            self.caption.configure(text="Brak danych")
            return
        frame = self.controller.frame(raw=self.show_raw.get())
        shown = self.table.show(frame, index_label="#", max_rows=PREVIEW_ROWS)
        self.caption.configure(text=f"Pokazano {shown} z {len(frame)} rekordów")


# ---------------------------------------------------------------------- profil


class ProfileTab(ttk.Frame):
    SUMMARY = (
        ("rows", "Rekordy"),
        ("columns", "Kolumny"),
        ("missing", "Braki (komórki)"),
        ("duplicates", "Pełne duplikaty"),
        ("invalid", "Błędne wpisy w kolumnach liczbowych"),
        ("constant", "Kolumny stałe"),
    )

    def __init__(self, master: tk.Misc, controller: AppController) -> None:
        super().__init__(master, padding=8)
        self.controller = controller
        summary = ttk.LabelFrame(self, text="Podsumowanie", padding=8)
        summary.pack(fill="x")
        figures = ttk.Frame(summary)
        figures.pack(anchor="w")
        self.values: dict[str, ttk.Label] = {}
        for i, (key, label) in enumerate(self.SUMMARY):
            ttk.Label(figures, text=f"{label}:").grid(row=i // 3, column=(i % 3) * 2, sticky="w", padx=(0, 4), pady=2)
            value = ttk.Label(figures, text="—", font=("Segoe UI", 10, "bold"), width=14)
            value.grid(row=i // 3, column=(i % 3) * 2 + 1, sticky="w", padx=(0, 24), pady=2)
            self.values[key] = value
        self.invalid_details = ttk.Label(summary, text="", foreground="#a33", wraplength=1150, justify="left")
        self.invalid_details.pack(anchor="w", pady=(4, 0))

        panes = ttk.PanedWindow(self, orient="vertical")
        panes.pack(fill="both", expand=True, pady=(8, 0))
        columns_box = ttk.LabelFrame(panes, text="Kolumny: typ, braki, unikalność", padding=4)
        self.columns_table = DataTable(columns_box, height=9)
        self.columns_table.pack(fill="both", expand=True)
        stats_box = ttk.LabelFrame(panes, text="Statystyki opisowe kolumn liczbowych", padding=4)
        self.stats_table = DataTable(stats_box, height=8)
        self.stats_table.pack(fill="both", expand=True)
        panes.add(columns_box, weight=1)
        panes.add(stats_box, weight=1)

    def refresh(self) -> None:
        if not self.controller.has_data:
            for label in self.values.values():
                label.configure(text="—")
            self.invalid_details.configure(text="")
            self.columns_table.clear()
            self.stats_table.clear()
            return
        profile = self.controller.profile()
        table = profile.column_table
        invalid = sum(sum(t.values()) for t in profile.invalid_tokens.values())
        figures = {
            "rows": profile.rows,
            "columns": profile.columns,
            "missing": f"{profile.total_missing} ({profile.total_missing / max(profile.rows * profile.columns, 1):.2%})",
            "duplicates": profile.duplicate_rows,
            "invalid": invalid,
            "constant": int(table["constant"].sum()),
        }
        for key, value in figures.items():
            self.values[key].configure(text=str(value))
        details = "; ".join(
            f"{column}: {', '.join(repr(t) for t in tokens)}" for column, tokens in profile.invalid_tokens.items()
        )
        self.invalid_details.configure(text=f"Nieliczbowe wpisy → {details}" if details else "")
        renamed = table.rename(
            columns={"dtype": "typ", "kind": "rodzaj", "non_null": "niepuste", "missing": "braki",
                     "missing_pct": "braki %", "unique": "unikalne", "constant": "stała"}
        )
        self.columns_table.show(renamed, index_label="kolumna")
        self.stats_table.show(profile.numeric_stats.round(4), index_label="kolumna")


# ------------------------------------------------------------------ czyszczenie


class CleaningTab(ttk.Frame):
    def __init__(self, master: tk.Misc, controller: AppController, runner: ActionRunner) -> None:
        super().__init__(master, padding=8)
        self.controller = controller
        self.runner = runner
        forms = ttk.Frame(self)
        forms.pack(fill="x")
        left, right = ttk.Frame(forms), ttk.Frame(forms)
        left.pack(side="left", fill="y", anchor="n")
        right.pack(side="left", fill="y", anchor="n", padx=(8, 0))
        self._build_pipeline(left)
        self._build_duplicates(left)
        self._build_coerce(left)
        self._build_outliers(left)
        self._build_missing(right)
        self._build_range(right)

        log_box = ttk.LabelFrame(self, text="Ślad zmian (dziennik operacji, najnowsze na górze)", padding=4)
        log_box.pack(fill="both", expand=True, pady=(4, 0))
        self.log_table = DataTable(log_box, height=8)
        self.log_table.pack(fill="both", expand=True)

    # -- formularze

    def _section(self, parent: ttk.Frame, title: str) -> ttk.LabelFrame:
        box = ttk.LabelFrame(parent, text=title, padding=6)
        box.pack(fill="x", pady=(0, 6))
        return box

    def _build_pipeline(self, parent: ttk.Frame) -> None:
        box = self._section(parent, "Pipeline z pliku konfiguracji")
        ttk.Label(box, text=str(self.controller.cleaning_config)).grid(row=0, column=0, sticky="w")
        ttk.Button(box, text="Uruchom cały pipeline", command=self._run_pipeline).grid(row=0, column=1, **PAD)

    def _build_duplicates(self, parent: ttk.Frame) -> None:
        box = self._section(parent, "Duplikaty")
        self.duplicates_label = ttk.Label(box, text="Pełne duplikaty: —")
        self.duplicates_label.grid(row=0, column=0, sticky="w")
        ttk.Button(box, text="Usuń pełne duplikaty", command=self._drop_duplicates).grid(row=0, column=1, **PAD)

    def _build_coerce(self, parent: ttk.Frame) -> None:
        box = self._section(parent, "Konwersja na liczby (błędne wpisy → brak)")
        self.coerce_column = ChoiceBox(box)
        self.coerce_column.grid(row=0, column=0, **PAD)
        ttk.Button(box, text="Konwertuj", command=self._coerce).grid(row=0, column=1, **PAD)

    def _build_missing(self, parent: ttk.Frame) -> None:
        box = self._section(parent, "Braki danych")
        ttk.Label(box, text="Kolumna").grid(row=0, column=0, sticky="w")
        self.missing_column = ChoiceBox(box)
        self.missing_column.grid(row=0, column=1, **PAD)
        ttk.Label(box, text="Strategia").grid(row=1, column=0, sticky="w")
        self.missing_strategy = LabeledChoice(box, MISSING_LABELS)
        self.missing_strategy.grid(row=1, column=1, **PAD)
        ttk.Label(box, text="Wartość (dla stałej)").grid(row=2, column=0, sticky="w")
        entry, self.missing_value = labeled_entry(box, width=26)
        entry.grid(row=2, column=1, **PAD)
        ttk.Button(box, text="Zastosuj", command=self._fill_missing).grid(row=3, column=1, sticky="e", **PAD)

    def _build_range(self, parent: ttk.Frame) -> None:
        box = self._section(parent, "Reguła zakresu poprawnych wartości")
        ttk.Label(box, text="Kolumna").grid(row=0, column=0, sticky="w")
        self.range_column = ChoiceBox(box)
        self.range_column.grid(row=0, column=1, columnspan=3, sticky="w", **PAD)
        ttk.Label(box, text="min").grid(row=1, column=0, sticky="w")
        min_entry, self.range_min = labeled_entry(box)
        min_entry.grid(row=1, column=1, **PAD)
        ttk.Label(box, text="max").grid(row=1, column=2, sticky="w")
        max_entry, self.range_max = labeled_entry(box)
        max_entry.grid(row=1, column=3, **PAD)
        ttk.Label(box, text="Akcja").grid(row=2, column=0, sticky="w")
        self.range_action = LabeledChoice(box, RANGE_ACTION_LABELS)
        self.range_action.grid(row=2, column=1, columnspan=3, sticky="w", **PAD)
        buttons = ttk.Frame(box)
        buttons.grid(row=3, column=0, columnspan=4, sticky="e")
        ttk.Button(buttons, text="Sprawdź (bez zmian)", command=self._check_range).pack(side="left", **PAD)
        ttk.Button(buttons, text="Zastosuj", command=self._apply_range).pack(side="left", **PAD)

    def _build_outliers(self, parent: ttk.Frame) -> None:
        box = self._section(parent, "Obserwacje odstające (IQR)")
        ttk.Label(box, text="Kolumna").grid(row=0, column=0, sticky="w")
        self.outlier_column = ChoiceBox(box)
        self.outlier_column.grid(row=0, column=1, columnspan=3, sticky="w", **PAD)
        ttk.Label(box, text="k").grid(row=1, column=0, sticky="w")
        factor_entry, self.outlier_factor = labeled_entry(box, width=5, default="1.5")
        factor_entry.grid(row=1, column=1, sticky="w", **PAD)
        self.outlier_action = LabeledChoice(box, OUTLIER_ACTION_LABELS, width=16)
        self.outlier_action.grid(row=1, column=2, **PAD)
        ttk.Button(box, text="Zastosuj", command=self._outliers).grid(row=1, column=3, **PAD)

    # -- akcje

    def _run_pipeline(self) -> None:
        self.runner.run(
            self.controller.run_config_pipeline,
            lambda result: f"Pipeline: {len(result.records)} operacji, ostrzeżenia: {len(result.warnings)}",
        )

    def _drop_duplicates(self) -> None:
        self.runner.run(self.controller.drop_duplicates, lambda r: f"Usunięto duplikatów: {r.rows_affected}")

    def _coerce(self) -> None:
        self.runner.run(
            lambda: self.controller.coerce_numeric(self.coerce_column.value),
            lambda r: f"Konwersja {', '.join(r.columns)}: błędnych wpisów zamienionych na brak: {r.cells_changed}",
        )

    def _fill_missing(self) -> None:
        self.runner.run(
            lambda: self.controller.fill_missing(
                self.missing_column.value, self.missing_strategy.value, self.missing_value.get()
            ),
            lambda r: f"Braki w {', '.join(r.columns) or self.missing_column.value}: obsłużono {r.rows_affected} rekordów",
        )

    def _check_range(self) -> None:
        self.runner.run(
            lambda: self.controller.count_range_violations(
                self.range_column.value, self.range_min.get(), self.range_max.get()
            ),
            lambda count: f"Reguła wykrywa {count} rekordów poza zakresem — dane NIE zostały zmienione.",
        )

    def _apply_range(self) -> None:
        self.runner.run(
            lambda: self.controller.apply_range(
                self.range_column.value, self.range_min.get(), self.range_max.get(), self.range_action.value
            ),
            lambda r: f"Reguła zakresu ({self.range_action.variable.get()}): {r.rows_affected} rekordów",
        )

    def _outliers(self) -> None:
        self.runner.run(
            lambda: self.controller.handle_outliers(
                self.outlier_column.value, self.outlier_factor.get(), self.outlier_action.value
            ),
            lambda r: f"Outliery IQR ({self.outlier_action.variable.get()}): {r.rows_affected} rekordów",
        )

    # -- odświeżanie

    def refresh(self) -> None:
        has_data = self.controller.has_data
        numeric = self.controller.numeric_columns()
        invalid = list(self.controller.profile().invalid_tokens) if has_data else []
        self.coerce_column.set_choices(invalid)
        self.missing_column.set_choices(self.controller.columns_with_missing())
        self.range_column.set_choices(numeric)
        self.outlier_column.set_choices(
            [c for c in numeric if not c.endswith(("_outlier_iqr", "_out_of_range"))]
        )
        if not has_data:
            self.duplicates_label.configure(text="Pełne duplikaty: —")
            self.log_table.clear()
            return
        duplicates = int(self.controller.frame().duplicated().sum())
        self.duplicates_label.configure(text=f"Pełne duplikaty: {duplicates}")
        log = self.controller.audit_log()
        log = log.drop(columns=["timestamp"]).rename(
            columns={"step": "krok", "operation": "operacja", "columns": "kolumny", "params": "parametry",
                     "rows_before": "przed", "rows_after": "po", "rows_affected": "rekordy",
                     "cells_changed": "komórki", "unrelated_columns_unchanged": "inne kolumny bez zmian"}
        )
        self.log_table.show(log.iloc[::-1], max_rows=500)  # najnowsze na górze


# ------------------------------------------------------------------------ wykres


KIND_HINTS = {
    "histogram": "Histogram: X = kolumna liczbowa (niestała). Opcjonalnie liczba przedziałów i przycięcie widoku.",
    "scatter": "Wykres punktowy: X i Y = dwie różne kolumny liczbowe; kolor = kategoria (≤ 3 wartości).",
    "box": "Wykres pudełkowy: Y = kolumna liczbowa; X = opcjonalne grupowanie "
           "(dla kolumny liczbowej ustaw podział X na grupy).",
    "bar": "Wykres słupkowy: X = kategorie (dla kolumny liczbowej ustaw podział na grupy); "
           "Y + agregacja = wartość słupka (bez Y: liczba rekordów).",
}
# które pola są aktywne dla danego rodzaju wykresu
ACTIVE_FIELDS = {
    "histogram": {"x", "bins", "trim"},
    "scatter": {"x", "y", "hue", "trim"},
    "box": {"x", "y", "x_bins"},
    "bar": {"x", "y", "agg", "x_bins"},
}
OPTIONAL_ROLES = {"box": {"x"}, "bar": {"y"}, "scatter": {"hue"}}


class ChartTab(ttk.Frame):
    def __init__(self, master: tk.Misc, controller: AppController, runner: ActionRunner) -> None:
        super().__init__(master, padding=8)
        self.controller = controller
        self.runner = runner
        form = ttk.LabelFrame(self, text="Parametry wykresu", padding=8)
        form.pack(side="left", fill="y")

        ttk.Label(form, text="Rodzaj").grid(row=0, column=0, sticky="w")
        self.kind = LabeledChoice(form, dict(CHART_NAMES))
        self.kind.grid(row=0, column=1, sticky="w", **PAD)
        self.kind.bind("<<ComboboxSelected>>", lambda _e: self.refresh())

        self.x = self._choice(form, 1, "Oś X / kategorie")
        self.y = self._choice(form, 2, "Oś Y / wartości")
        self.hue = self._choice(form, 3, "Kolor wg kategorii", optional=True)
        ttk.Label(form, text="Agregacja").grid(row=4, column=0, sticky="w")
        self.agg = LabeledChoice(form, dict(AGG_NAMES))
        self.agg.grid(row=4, column=1, sticky="w", **PAD)
        self.bins_entry, self.bins = self._entry(form, 5, "Przedziały histogramu (puste = auto)")
        self.x_bins_entry, self.x_bins = self._entry(form, 6, "Podział X na grupy (2–20)")
        self.trim_entry, self.trim = self._entry(form, 7, "Przycięcie widoku [%] (np. 1)")

        self.hint = ttk.Label(form, text="", wraplength=330, foreground="#52514e")
        self.hint.grid(row=8, column=0, columnspan=2, sticky="w", pady=(8, 4))
        buttons = ttk.Frame(form)
        buttons.grid(row=9, column=0, columnspan=2, sticky="e", pady=4)
        ttk.Button(buttons, text="Sprawdź parametry", command=self._check).pack(side="left", padx=(0, 6))
        self.draw_button = ttk.Button(buttons, text="Rysuj wykres", command=self.draw)
        self.draw_button.pack(side="left", padx=(0, 6))
        self.save_button = ttk.Button(buttons, text="Zapisz wykres…", command=self.save_chart)
        self.save_button.pack(side="left")
        self.result = ttk.Label(form, text="", wraplength=330)
        self.result.grid(row=10, column=0, columnspan=2, sticky="w")
        # wyjaśnienie, dlaczego część kolumn nie ma na listach (tekst przez błędne wpisy)
        self.hidden_note = ttk.Label(form, text="", wraplength=330, foreground="#a35a00")
        self.hidden_note.grid(row=11, column=0, columnspan=2, sticky="w", pady=(8, 0))

        # Podgląd: canvas matplotlib osadzony w ramce; przy każdym rysowaniu poprzedni jest usuwany.
        self.preview = ttk.LabelFrame(self, text="Podgląd wykresu", padding=8)
        self.preview.pack(side="left", fill="both", expand=True, padx=(8, 0))
        self.placeholder = ttk.Label(self.preview, text="", foreground="#898781", wraplength=500, justify="center")
        self.canvas: FigureCanvasTkAgg | None = None
        self.toolbar: NavigationToolbar2Tk | None = None
        self.figure: Figure | None = None
        self.spec: ChartSpec | None = None  # parametry narysowanego wykresu (do eksportu)
        self._show_placeholder("Wybierz parametry i kliknij „Rysuj wykres”.")

    def _choice(self, form: ttk.Frame, row: int, label: str, optional: bool = False) -> ChoiceBox:
        ttk.Label(form, text=label).grid(row=row, column=0, sticky="w")
        box = ChoiceBox(form, optional=optional)
        box.grid(row=row, column=1, sticky="w", **PAD)
        return box

    def _entry(self, form: ttk.Frame, row: int, label: str) -> tuple[ttk.Entry, tk.StringVar]:
        ttk.Label(form, text=label).grid(row=row, column=0, sticky="w")
        entry, variable = labeled_entry(form, width=8)
        entry.grid(row=row, column=1, sticky="w", **PAD)
        return entry, variable

    def current_spec(self):
        kind = self.kind.value
        active = ACTIVE_FIELDS[kind]

        def pick(name: str, value: str) -> str:
            return value if name in active else ""

        return self.controller.chart_spec(
            kind,
            x=pick("x", self.x.value),
            y=pick("y", self.y.value),
            hue=pick("hue", self.hue.value),
            bins_text=pick("bins", self.bins.get()),
            x_bins_text=pick("x_bins", self.x_bins.get()),
            agg=self.agg.value if "agg" in active else "count",
            trim_text=pick("trim", self.trim.get()),
        )

    def _check(self) -> None:
        def check() -> Any:
            spec = self.current_spec()
            self.controller.build_chart(spec)  # rzuca ChartError przy złym wyborze
            return spec

        spec = self.runner.run(check, lambda s: "Parametry wykresu poprawne.")
        if spec is None:
            self._blocked()
        else:
            self.result.configure(text="✓ Parametry poprawne — wykres można narysować.", foreground="#006300")

    def _blocked(self) -> None:
        self.result.configure(text="✗ Wykres zablokowany — szczegóły w komunikacie.", foreground="#b8302f")

    # ------------------------------------------------------------ osadzanie wykresu

    def draw(self) -> None:
        """Rysuje wykres z bieżących parametrów; błędny wybór → komunikat, stary wykres zostaje."""
        def build() -> tuple[ChartSpec, Figure]:
            spec = self.current_spec()
            return spec, self.controller.build_chart(spec)

        built = self.runner.run(build, lambda b: f"Narysowano: {b[1].axes[0].get_title(loc='left')}")
        if built is None:
            self._blocked()
            return
        self.spec, figure = built
        self._show_figure(figure)
        self.result.configure(text="✓ Wykres narysowany.", foreground="#006300")

    def _show_figure(self, figure: Figure) -> None:
        self._clear_preview()
        self.figure = figure
        self.canvas = FigureCanvasTkAgg(figure, master=self.preview)
        # pasek matplotlib: przybliżanie, przesuwanie, powrót do widoku wyjściowego
        self.toolbar = NavigationToolbar2Tk(self.canvas, self.preview, pack_toolbar=False)
        self.toolbar.update()
        self.toolbar.pack(side="bottom", fill="x")
        widget = self.canvas.get_tk_widget()
        widget.pack(fill="both", expand=True)
        # Przy skalowaniu ekranu (np. 150%) matplotlib po wyświetleniu powiększa figurę o tę skalę,
        # ale nie dopasowuje jej z powrotem do miejsca w oknie — wykres byłby ucięty.
        widget.bind("<Map>", lambda _e: self.after_idle(self._fit_to_preview), add="+")
        self.canvas.draw()
        self.after_idle(self._fit_to_preview)
        self._update_buttons()

    def _fit_to_preview(self) -> None:
        """Dopasowuje figurę do rzeczywistego rozmiaru podglądu (w pikselach ekranu)."""
        if self.canvas is None:
            return
        widget = self.canvas.get_tk_widget()
        width, height = widget.winfo_width(), widget.winfo_height()
        if width > 1 and height > 1 and (width, height) != self.canvas.get_width_height(physical=True):
            self.canvas.resize(SimpleNamespace(width=width, height=height))

    def _clear_preview(self) -> None:
        """Usuwa poprzedni canvas i pasek narzędzi. Bez tego każde rysowanie dokładałoby nowy
        widżet pod starym, a stare wykresy zostawałyby w pamięci.
        Kolejność ma znaczenie: figura jest czyszczona, póki jej pasek narzędzi jeszcze istnieje."""
        if self.figure is not None:
            self.figure.clear()  # zwalnia osie i dane wykresu (Figure nie jest w pyplot)
            self.figure = None
        if self.toolbar is not None:
            self.toolbar.destroy()
            self.toolbar = None
        if self.canvas is not None:
            self.canvas.get_tk_widget().destroy()
            self.canvas = None
        self.placeholder.pack_forget()

    def _show_placeholder(self, text: str) -> None:
        self._clear_preview()
        self.spec = None
        self.placeholder.configure(text=text)
        self.placeholder.pack(expand=True)
        self._update_buttons()

    def data_changed(self, new_file: bool) -> None:
        """Po zmianie zbioru wykres jest rysowany ponownie z tymi samymi parametrami (np. żeby
        zobaczyć efekt czyszczenia). Gdy to niemożliwe — podgląd jest czyszczony z wyjaśnieniem."""
        if self.spec is None:
            return
        if new_file or not self.controller.has_data:
            self._show_placeholder("Wczytano inne dane — wybierz parametry i narysuj wykres ponownie.")
            return
        try:
            figure = self.controller.build_chart(self.spec)
        except ValueError as exc:  # ChartError: np. kolumna zniknęła albo stała się stała
            self._show_placeholder(f"Dane się zmieniły i poprzedni wykres nie jest już poprawny:\n{exc}")
            return
        self._show_figure(figure)
        self.result.configure(text="↻ Wykres odświeżony po zmianie danych.", foreground="#1c5cab")

    def save_chart(self, path: str | None = None) -> Path | None:
        """Zapis narysowanego wykresu do PNG/PDF/SVG (format wg rozszerzenia)."""
        if self.spec is None:
            self.runner.run(self._require_chart)
            return None
        if path is None:
            path = filedialog.asksaveasfilename(
                parent=self,
                title="Zapisz wykres",
                initialdir=Path("output") if Path("output").is_dir() else Path.cwd(),
                initialfile="wykres.png",
                defaultextension=".png",
                filetypes=[("PNG", "*.png"), ("PDF", "*.pdf"), ("SVG", "*.svg")],
            )
            if not path:
                return None  # użytkownik anulował
        spec = self.spec
        return self.runner.run(
            lambda: self.controller.export_chart(spec, path),
            lambda p: f"Zapisano wykres: {p}",
        )

    @staticmethod
    def _require_chart() -> None:
        raise ParameterError("Najpierw narysuj wykres (przycisk „Rysuj wykres”).")

    def _update_buttons(self) -> None:
        self.save_button.configure(state="normal" if self.spec is not None else "disabled")

    def refresh(self) -> None:
        kind = self.kind.value
        active = ACTIVE_FIELDS[kind]
        optional = OPTIONAL_ROLES.get(kind, set())
        for role, box in (("x", self.x), ("y", self.y), ("hue", self.hue)):
            box.optional = role in optional or role == "hue"
            box.set_choices(self.controller.chart_columns(kind, role) if role in active else [])
            box.set_enabled(role in active and self.controller.has_data)
        self.agg.set_enabled("agg" in active)
        for name, entry in (("bins", self.bins_entry), ("x_bins", self.x_bins_entry), ("trim", self.trim_entry)):
            entry.configure(state="normal" if name in active else "disabled")
        self.hint.configure(text=KIND_HINTS[kind])
        hidden = self.controller.columns_needing_conversion()
        self.hidden_note.configure(
            text=(
                f"Niedostępne na listach: {', '.join(hidden)} — kolumny zawierają błędne wpisy "
                "(np. „?”, „brak”), więc są tekstem. Użyj „Czyszczenie → Uruchom cały pipeline” "
                "albo „Konwertuj”, aby stały się liczbowe."
            )
            if hidden
            else ""
        )
        self.draw_button.configure(state="normal" if self.controller.has_data else "disabled")
        self._update_buttons()
        self.result.configure(text="")
