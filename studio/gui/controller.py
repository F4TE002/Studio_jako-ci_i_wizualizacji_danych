"""Kontroler aplikacji — cała logika GUI bez zależności od Tkinter.

Okno (``studio.gui.app``) tylko wywołuje metody kontrolera i odświeża widoki, gdy kontroler
ogłosi zmianę zbioru. Dzięki temu:

* stan sesji jest w jednym miejscu (``AppController.session``) — bez zmiennych globalnych,
* każdy scenariusz (wczytanie, błędny plik, operacja, reset, wybór kolumn) da się
  przetestować automatycznie bez uruchamiania okna,
* błąd przy wczytywaniu nowego pliku nie niszczy poprzednio wczytanej sesji.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any, Callable

import pandas as pd
from matplotlib.figure import Figure

from studio import cleaning
from studio.loading import LoadInfo, load_csv
from studio.pipeline import PipelineResult, load_config, run_pipeline
from studio.profiling import DataProfile, invalid_numeric_tokens, numeric_columns
from studio.quality import RangeRule, RuleError
from studio.report import build_session_report
from studio.session import DataSession, OperationRecord
from studio.visualization import (
    CHART_KINDS,
    EXPORT_FORMATS,
    ChartSpec,
    build_chart,
    save_figure,
    valid_columns,
)

DEFAULT_CLEANING_CONFIG = Path("config/cleaning_config.json")
SEPARATOR_CHOICES: dict[str, str | None] = {
    "automatycznie": None,
    "przecinek ,": ",",
    "średnik ;": ";",
    "tabulator": "\t",
    "kreska |": "|",
}
ENCODING_CHOICES: dict[str, str | None] = {
    "automatycznie": None,
    "UTF-8": "utf-8-sig",
    "Windows-1250": "cp1250",
    "ISO-8859-2": "iso-8859-2",
}


class ParameterError(ValueError):
    """Niepoprawny parametr wpisany przez użytkownika (komunikat wskazuje poprawny format)."""


class NoDataError(RuntimeError):
    """Operacja wymaga wczytanego zbioru."""


class Change(Enum):
    """Rodzaj zmiany — widoki mogą na tej podstawie zdecydować, co odświeżyć."""

    LOADED = "wczytano nowy plik"
    MODIFIED = "zmieniono dane"
    RESET = "przywrócono dane surowe"


Listener = Callable[[Change], None]


@dataclass(frozen=True)
class ExportResult:
    """Wynik zapisu CSV: plik został zapisany i ponownie wczytany do kontroli."""

    path: Path
    rows: int
    columns: int


@dataclass(frozen=True)
class LoadOptions:
    separator: str | None = None
    encoding: str | None = None
    skip_bad_lines: bool = False


# --------------------------------------------------------------- parsowanie pól


def parse_float(text: str, field: str, required: bool = True) -> float | None:
    """Zamienia tekst z pola na liczbę; akceptuje przecinek dziesiętny („0,5”)."""
    text = (text or "").strip()
    if not text:
        if required:
            raise ParameterError(f"Pole „{field}” jest puste — wpisz liczbę, np. 1.5.")
        return None
    try:
        return float(text.replace(",", "."))
    except ValueError as exc:
        raise ParameterError(f"Pole „{field}” musi być liczbą (np. 1.5), wpisano „{text}”.") from exc


def parse_int(text: str, field: str, minimum: int, maximum: int | None = None) -> int | None:
    """Liczba całkowita z zakresu albo ``None`` dla pustego pola (= wartość automatyczna)."""
    text = (text or "").strip()
    if not text:
        return None
    try:
        value = int(text)
    except ValueError as exc:
        raise ParameterError(f"Pole „{field}” musi być liczbą całkowitą, wpisano „{text}”.") from exc
    if value < minimum or (maximum is not None and value > maximum):
        upper = f" i ≤ {maximum}" if maximum is not None else ""
        raise ParameterError(f"Pole „{field}” musi być ≥ {minimum}{upper}, wpisano {value}.")
    return value


WRITE_HINT = "Wybierz inny katalog lub zamknij plik w innym programie (np. Excelu)."


def _require_path(path: str | Path, suffixes: tuple[str, ...], what: str) -> Path:
    """Sprawdza ścieżkę zapisu, zanim cokolwiek zostanie zapisane."""
    if not str(path).strip():
        raise ParameterError(f"Nie podano nazwy {what}.")
    path = Path(path)
    if path.suffix.lower() not in suffixes:
        raise ParameterError(
            f"Nieobsługiwane rozszerzenie „{path.suffix or '(brak)'}” dla {what}. "
            f"Dozwolone: {', '.join(suffixes)}."
        )
    return path


def require_choice(value: str, field: str) -> str:
    if not value:
        raise ParameterError(f"Nie wybrano: {field}. Wybierz pozycję z listy.")
    return value


# --------------------------------------------------------------- kontroler


class AppController:
    """Stan aplikacji i operacje wywoływane z GUI."""

    def __init__(self, cleaning_config: Path = DEFAULT_CLEANING_CONFIG) -> None:
        self.cleaning_config = cleaning_config
        self._session: DataSession | None = None
        self._listeners: list[Listener] = []

    # ------------------------------------------------------------ obserwatorzy

    def subscribe(self, listener: Listener) -> None:
        self._listeners.append(listener)

    def _notify(self, change: Change) -> None:
        for listener in list(self._listeners):
            listener(change)

    # ------------------------------------------------------------------- stan

    @property
    def has_data(self) -> bool:
        return self._session is not None

    @property
    def session(self) -> DataSession:
        if self._session is None:
            raise NoDataError("Najpierw wczytaj plik CSV (przycisk „Otwórz CSV…”).")
        return self._session

    @property
    def source(self) -> LoadInfo | None:
        return self._session.source if self._session else None

    def frame(self, raw: bool = False) -> pd.DataFrame:
        return self.session.raw if raw else self.session.current

    def profile(self) -> DataProfile:
        return self.session.profile()

    def audit_log(self) -> pd.DataFrame:
        return self.session.audit_frame()

    def status_text(self) -> str:
        if self._session is None:
            return "Brak danych — wczytaj plik CSV."
        info, current = self._session.source, self._session.current
        name = info.path.name if info else "dane"
        changes = sum(1 for r in self._session.audit_log if r.operation != "reset do danych surowych")
        return (
            f"{name}: {len(current)} rekordów × {current.shape[1]} kolumn "
            f"(surowe: {len(self._session.raw)}) · operacji w dzienniku: {changes}"
        )

    # ------------------------------------------------------------- wczytywanie

    def load_csv(self, path: str | Path, options: LoadOptions = LoadOptions()) -> LoadInfo:
        """Wczytuje plik. Przy błędzie poprzednia sesja zostaje nietknięta (wyjątek idzie do GUI)."""
        session = DataSession.from_csv(
            path,
            separator=options.separator,
            encoding=options.encoding,
            on_bad_lines="skip" if options.skip_bad_lines else "error",
        )
        self._session = session
        self._notify(Change.LOADED)
        assert session.source is not None
        return session.source

    def reset(self) -> None:
        self.session.reset()
        self._notify(Change.RESET)

    # --------------------------------------------------------------- operacje

    def _apply(self, operation: Callable[[DataSession], OperationRecord]) -> OperationRecord:
        record = operation(self.session)
        self._notify(Change.MODIFIED)
        return record

    def drop_duplicates(self) -> OperationRecord:
        return self._apply(lambda s: s.drop_duplicates())

    def coerce_numeric(self, column: str) -> OperationRecord:
        column = require_choice(column, "kolumna")
        return self._apply(lambda s: s.coerce_numeric(column))

    def fill_missing(self, column: str, strategy: str, value_text: str = "") -> OperationRecord:
        column = require_choice(column, "kolumna")
        strategy = require_choice(strategy, "strategia braków")
        value: Any = None
        if strategy == "constant":
            if not value_text.strip():
                raise ParameterError("Strategia „constant” wymaga wpisania wartości.")
            is_numeric = column in numeric_columns(self.session.current)
            value = parse_float(value_text, "wartość") if is_numeric else value_text.strip()
        return self._apply(lambda s: s.fill_missing(column, strategy, value))  # type: ignore[arg-type]

    def apply_range(self, column: str, min_text: str, max_text: str, action: str) -> OperationRecord:
        rule = self.range_rule(column, min_text, max_text)
        action = require_choice(action, "akcja")
        return self._apply(lambda s: s.apply_range_rule(rule, action))  # type: ignore[arg-type]

    def range_rule(self, column: str, min_text: str, max_text: str) -> RangeRule:
        column = require_choice(column, "kolumna")
        try:
            return RangeRule(column, parse_float(min_text, "min", False), parse_float(max_text, "max", False))
        except RuleError as exc:
            raise ParameterError(str(exc)) from exc

    def count_range_violations(self, column: str, min_text: str, max_text: str) -> int:
        """Podgląd reguły: ile rekordów ją narusza — bez zmiany danych."""
        rule = self.range_rule(column, min_text, max_text)
        return int(rule.violation_mask(self.session.current).sum())

    def handle_outliers(self, column: str, factor_text: str, action: str) -> OperationRecord:
        column = require_choice(column, "kolumna")
        factor = parse_float(factor_text or "1.5", "współczynnik IQR")
        if factor is None or factor <= 0:
            raise ParameterError("Współczynnik IQR musi być dodatni (typowo 1.5 lub 3).")
        action = require_choice(action, "akcja")
        return self._apply(lambda s: s.handle_outliers(column, factor, action))  # type: ignore[arg-type]

    def run_config_pipeline(self) -> PipelineResult:
        """Wykonuje pełny pipeline z pliku konfiguracji (ten sam co w skrypcie ``studio.cli``)."""
        config = load_config(self.cleaning_config)
        result = run_pipeline(self.session, config)
        self._notify(Change.MODIFIED)
        return result

    # --------------------------------------------------- listy kolumn do kontrolek

    def all_columns(self) -> list[str]:
        return list(self.session.current.columns) if self.has_data else []

    def numeric_columns(self) -> list[str]:
        return numeric_columns(self.session.current) if self.has_data else []

    def columns_with_missing(self) -> list[str]:
        if not self.has_data:
            return []
        current = self.session.current
        return [c for c in current.columns if current[c].isna().any()]

    def columns_needing_conversion(self) -> list[str]:
        """Kolumny liczbowe zapisane jako tekst przez błędne wpisy („?”, „brak”…). Nie trafiają
        na listy wykresów, dopóki użytkownik ich nie przekonwertuje."""
        return list(invalid_numeric_tokens(self.session.current)) if self.has_data else []

    def chart_columns(self, kind: str, role: str) -> list[str]:
        """Kolumny poprawne dla danego rodzaju wykresu i roli (X / Y / kolor)."""
        if not self.has_data or kind not in CHART_KINDS:
            return []
        return valid_columns(self.session.current, kind, role)  # type: ignore[arg-type]

    # ---------------------------------------------------------- parametry wykresu

    def chart_spec(
        self,
        kind: str,
        x: str = "",
        y: str = "",
        hue: str = "",
        bins_text: str = "",
        x_bins_text: str = "",
        agg: str = "count",
        trim_text: str = "",
    ) -> ChartSpec:
        """Buduje ChartSpec z wartości pól formularza (puste pole = brak/automatycznie)."""
        kind = require_choice(kind, "rodzaj wykresu")
        trim_percent = parse_float(trim_text, "przycięcie widoku [%]", required=False)
        if trim_percent is not None and not 0 < trim_percent < 50:
            raise ParameterError("Przycięcie widoku podaj w procentach z przedziału (0; 50), np. 1.")
        return ChartSpec(
            kind=kind,  # type: ignore[arg-type]
            x=x or None,
            y=y or None,
            hue=hue or None,
            bins=parse_int(bins_text, "liczba przedziałów histogramu", 2, 200),
            x_bins=parse_int(x_bins_text, "podział X na grupy", 2, 20),
            agg=agg or "count",  # type: ignore[arg-type]
            trim_quantile=trim_percent / 100 if trim_percent is not None else None,
        )

    def build_chart(self, spec: ChartSpec) -> Figure:
        """Buduje wykres (Figure) dla bieżących danych; błędne parametry → ChartError."""
        return build_chart(self.session.current, spec)

    # ----------------------------------------------------------------- eksport

    def export_cleaned_csv(self, path: str | Path) -> ExportResult:
        """Zapisuje bieżące dane do CSV i od razu wczytuje plik ponownie, żeby potwierdzić,
        że eksport jest poprawny (ta sama liczba rekordów i kolumn)."""
        path = _require_path(path, (".csv",), "pliku CSV")
        self.session.export_current(path)
        reloaded, _ = load_csv(path)
        expected = self.session.current.shape
        if reloaded.shape != expected:
            raise OSError(
                f"Kontrola zapisu nie powiodła się: zapisano {expected[0]}×{expected[1]}, "
                f"a ponownie wczytano {reloaded.shape[0]}×{reloaded.shape[1]}. Zapisz plik ponownie."
            )
        return ExportResult(path, *reloaded.shape)

    def export_report(self, path: str | Path) -> Path:
        """Raport zmian: ``.md`` — pełny raport przed/po z dziennikiem, ``.csv`` — sam dziennik."""
        path = _require_path(path, (".md", ".csv"), "raportu")
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            if path.suffix.lower() == ".csv":
                self.session.export_audit_log(path)
            else:
                path.write_text(build_session_report(self.session), encoding="utf-8")
        except OSError as exc:
            raise OSError(f"Nie można zapisać pliku {path}: {exc}. {WRITE_HINT}") from exc
        return path

    def export_chart(self, spec: ChartSpec, path: str | Path) -> Path:
        """Zapis wykresu do PNG / PDF / SVG. Wykres jest budowany od nowa w stałym rozmiarze,
        więc plik nie zależy od tego, jak duże jest okno aplikacji."""
        path = _require_path(path, EXPORT_FORMATS, "wykresu")
        return save_figure(self.build_chart(spec), path)


# Strategie i akcje pokazywane w GUI: wartość techniczna → opis dla użytkownika
MISSING_LABELS = {
    "median": "mediana (liczby)",
    "mean": "średnia (liczby)",
    "mode": "dominanta",
    "constant": "stała wartość",
    "drop": "usuń rekordy",
}
RANGE_ACTION_LABELS = {
    "set_nan": "zamień na brak",
    "clip": "przytnij do granicy",
    "flag": "tylko oznacz",
    "drop": "usuń rekordy",
}
OUTLIER_ACTION_LABELS = {"flag": "tylko oznacz", "clip": "przytnij (winsoryzacja)", "drop": "usuń rekordy"}
assert set(MISSING_LABELS) == set(cleaning.MISSING_STRATEGIES)
assert set(RANGE_ACTION_LABELS) == set(cleaning.RANGE_ACTIONS)
assert set(OUTLIER_ACTION_LABELS) == set(cleaning.OUTLIER_ACTIONS)
