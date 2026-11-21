"""Analiza korelacji z interpretacją, która nie myli korelacji z przyczynowością.

Współczynnik korelacji opisuje wyłącznie **współzmienność** dwóch zmiennych.
Wszystkie generowane opisy używają neutralnych sformułowań („towarzyszą”, „współwystępują”)
i są opatrzone zastrzeżeniem :data:`CAUSALITY_NOTE`.
"""

from __future__ import annotations

from typing import Literal

import pandas as pd

from studio.labels import short_label
from studio.profiling import numeric_columns

CorrelationMethod = Literal["pearson", "spearman"]
CORRELATION_METHODS: tuple[str, ...] = ("pearson", "spearman")
METHOD_NAMES = {"pearson": "Pearsona", "spearman": "Spearmana"}

CAUSALITY_NOTE = (
    "Korelacja opisuje jedynie współzmienność dwóch zmiennych. Nie dowodzi, że jedna "
    "zmienna wpływa na drugą: obie mogą zależeć od trzeciego czynnika (np. położenia "
    "geograficznego), zależność może być odwrotna albo wynikać z budowy samych zmiennych."
)

# (próg |r|, nazwa) — skala zwyczajowo stosowana w statystyce opisowej
STRENGTH_SCALE: tuple[tuple[float, str], ...] = (
    (0.8, "bardzo silna"),
    (0.6, "silna"),
    (0.4, "umiarkowana"),
    (0.2, "słaba"),
    (0.0, "bardzo słaba"),
)


class CorrelationError(ValueError):
    """Korelacji nie da się policzyć dla podanych danych (komunikat dla użytkownika)."""


def strength_label(r: float) -> str:
    magnitude = abs(r)
    for threshold, name in STRENGTH_SCALE:
        if magnitude >= threshold:
            return name
    return STRENGTH_SCALE[-1][1]


def correlation_matrix(
    frame: pd.DataFrame, method: CorrelationMethod = "pearson", columns: list[str] | None = None
) -> pd.DataFrame:
    """Macierz korelacji kolumn liczbowych. Kolumny stałe są pomijane (korelacja nieokreślona)."""
    if method not in CORRELATION_METHODS:
        raise CorrelationError(f"Nieznana metoda korelacji: {method!r}. Dozwolone: {CORRELATION_METHODS}.")
    candidates = columns if columns is not None else numeric_columns(frame)
    non_numeric = [c for c in candidates if c not in numeric_columns(frame)]
    if non_numeric:
        raise CorrelationError(
            f"Kolumny nieliczbowe nie mogą być użyte w korelacji: {non_numeric}. "
            "Najpierw wykonaj konwersję typów."
        )
    usable = [c for c in candidates if frame[c].nunique(dropna=True) > 1]
    if len(usable) < 2:
        raise CorrelationError(
            "Do analizy korelacji potrzebne są co najmniej dwie niestałe kolumny liczbowe."
        )
    return frame[usable].corr(method=method)


def correlation_pairs(matrix: pd.DataFrame) -> pd.DataFrame:
    """Lista par zmiennych posortowana malejąco wg |r|."""
    rows = []
    columns = list(matrix.columns)
    for i, first in enumerate(columns):
        for second in columns[i + 1 :]:
            r = float(matrix.loc[first, second])
            rows.append(
                {
                    "var_1": first,
                    "var_2": second,
                    "r": r,
                    "abs_r": abs(r),
                    "strength": strength_label(r),
                    "direction": "dodatnia" if r > 0 else "ujemna",
                }
            )
    pairs = pd.DataFrame(rows, columns=["var_1", "var_2", "r", "abs_r", "strength", "direction"])
    return pairs.sort_values("abs_r", ascending=False, kind="stable").reset_index(drop=True)


def interpret_pair(var_1: str, var_2: str, r: float) -> str:
    """Zdanie opisujące współzmienność — bez sugerowania kierunku przyczynowego."""
    first, second = short_label(var_1), short_label(var_2)
    if abs(r) < 0.2:
        return (
            f"Między „{first}” a „{second}” praktycznie nie ma liniowej współzmienności "
            f"(r = {r:.2f}); nie wyklucza to zależności nieliniowej."
        )
    tendency = "wyższe" if r > 0 else "niższe"
    return (
        f"{strength_label(r).capitalize()} {'dodatnia' if r > 0 else 'ujemna'} korelacja "
        f"(r = {r:.2f}) między „{first}” a „{second}”: wyższym wartościom pierwszej zmiennej "
        f"towarzyszą zwykle {tendency} wartości drugiej. To współzmienność, nie dowód wpływu."
    )


def compare_pairs(before: pd.DataFrame, after: pd.DataFrame) -> pd.DataFrame:
    """Zestawienie r przed i po czyszczeniu dla wspólnych par zmiennych."""
    left = correlation_pairs(before).set_index(["var_1", "var_2"])["r"].rename("r_przed")
    right = correlation_pairs(after).set_index(["var_1", "var_2"])
    joined = right[["r", "strength"]].rename(columns={"r": "r_po", "strength": "siła_po"}).join(left)
    joined["zmiana"] = joined["r_po"] - joined["r_przed"]
    joined = joined.reset_index()
    order = joined["r_po"].abs().sort_values(ascending=False, kind="stable").index
    return joined.loc[order, ["var_1", "var_2", "r_przed", "r_po", "zmiana", "siła_po"]].reset_index(drop=True)
