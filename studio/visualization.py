"""Wykresy (Lab. 7): histogram, punktowy, pudełkowy, słupkowy oraz mapa korelacji.

Zasady:
* każda funkcja zwraca :class:`matplotlib.figure.Figure` (bez ``pyplot`` i bez stanu
  globalnego) — ten sam obiekt da się osadzić w Tkinter (``FigureCanvasTkAgg``) i zapisać,
* typy kolumn są walidowane **przed** rysowaniem; niepoprawny wybór kończy się
  :class:`ChartError` z komunikatem, jak to naprawić (np. kolumna stała lub tekstowa),
* każdy wykres ma tytuł, opisy osi i podtytuł z liczbą obserwacji,
* przycięcie widoku do percentyli (``trim_quantile``) zmienia **tylko wyświetlanie**
  i zawsze jest opisane w podtytule razem z liczbą ukrytych punktów.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Literal

import matplotlib as mpl
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.axes import Axes
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure

from studio.correlation import METHOD_NAMES, CorrelationMethod, correlation_matrix
from studio.labels import axis_label, short_label
from studio.profiling import column_kind, invalid_numeric_tokens

ChartKind = Literal["histogram", "scatter", "box", "bar"]
Aggregation = Literal["count", "mean", "median", "sum"]
CHART_KINDS: tuple[str, ...] = ("histogram", "scatter", "box", "bar")
CHART_NAMES = {"histogram": "histogram", "scatter": "wykres punktowy", "box": "wykres pudełkowy", "bar": "wykres słupkowy"}
AGGREGATIONS: tuple[str, ...] = ("count", "mean", "median", "sum")
AGG_NAMES = {"count": "Liczba rekordów", "mean": "Średnia", "median": "Mediana", "sum": "Suma"}
EXPORT_FORMATS: tuple[str, ...] = (".png", ".pdf", ".svg")

MAX_CATEGORIES = 20  # więcej słupków/pudełek jest nieczytelne
MAX_HUE_CATEGORIES = 3  # tyle kolorów pozostaje rozróżnialnych także dla daltonistów

# ---------------------------------------------------------------- styl i paleta
SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_SECONDARY = "#52514e"
MUTED = "#898781"
GRID = "#e1e0d9"
AXIS = "#c3c2b7"
SERIES = ("#2a78d6", "#eb6834", "#1baf7a")  # niebieski, pomarańczowy, morski — stała kolejność
COLOR_AFTER, COLOR_BEFORE = SERIES[0], SERIES[1]
DIVERGING = LinearSegmentedColormap.from_list(
    "niebieski_szary_czerwony", ["#184f95", "#6da7ec", "#f0efec", "#ee8f8e", "#b8302f"]
)

STYLE: dict[str, object] = {
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
    "savefig.facecolor": SURFACE,
    "axes.edgecolor": AXIS,
    "axes.linewidth": 0.8,
    "axes.labelcolor": INK_SECONDARY,
    "axes.labelsize": 10,
    "axes.titlecolor": INK,
    "axes.titlesize": 12,
    "axes.titleweight": "semibold",
    "axes.titlelocation": "left",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "axes.grid.axis": "y",
    "axes.axisbelow": True,
    "grid.color": GRID,
    "grid.linewidth": 0.6,
    "xtick.color": AXIS,
    "ytick.color": AXIS,
    "xtick.labelcolor": INK_SECONDARY,
    "ytick.labelcolor": INK_SECONDARY,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.frameon": False,
    "legend.fontsize": 9,
    "legend.title_fontsize": 9,
    "font.family": "sans-serif",
    "font.sans-serif": ["Segoe UI", "DejaVu Sans", "Arial"],
    "svg.fonttype": "none",  # tekst w SVG pozostaje tekstem (mniejszy plik, da się zaznaczyć)
    "pdf.fonttype": 42,
}


class ChartError(ValueError):
    """Wykresu nie można zbudować dla wybranych kolumn/parametrów (komunikat dla użytkownika)."""


@dataclass(frozen=True)
class ChartSpec:
    """Parametry wykresu — jedno źródło prawdy dla skryptu, testów i przyszłego GUI.

    Znaczenie pól zależy od rodzaju wykresu:

    ============  =====================  ==========================  =====================
    rodzaj        ``x``                  ``y``                       inne
    ============  =====================  ==========================  =====================
    histogram     kolumna liczbowa       —                           ``bins``
    scatter       kolumna liczbowa (X)   kolumna liczbowa (Y)        ``hue`` (≤ 3 kategorie)
    box           grupowanie (opcja)     kolumna liczbowa            ``x_bins``
    bar           kategorie              wartość do agregacji (opc.) ``agg``, ``x_bins``
    ============  =====================  ==========================  =====================

    ``x_bins`` dzieli liczbową kolumnę ``x`` na przedziały kwantylowe (równoliczne grupy).
    """

    kind: ChartKind
    x: str | None = None
    y: str | None = None
    hue: str | None = None
    bins: int | None = None
    x_bins: int | None = None
    agg: Aggregation = "count"
    trim_quantile: float | None = None
    title: str | None = None


# ---------------------------------------------------------------- formatowanie


def _fmt_int(value: int) -> str:
    return f"{value:,}".replace(",", " ")


def _fmt_num(value: float) -> str:
    if abs(value) >= 1000:
        return f"{value:,.0f}".replace(",", " ")
    return f"{value:.3g}"


def _set_titles(ax: Axes, title: str, subtitle: str = "") -> None:
    ax.set_title(title, pad=20 if subtitle else 8)
    if subtitle:
        ax.annotate(
            subtitle, xy=(0, 1), xycoords="axes fraction", xytext=(0, 5), textcoords="offset points",
            fontsize=9, color=INK_SECONDARY, va="bottom", ha="left",
        )


def _rotate_long_labels(ax: Axes, labels: list[str]) -> None:
    if len(labels) > 6 or max((len(s) for s in labels), default=0) > 8:
        for tick in ax.get_xticklabels():
            tick.set_rotation(30)
            tick.set_horizontalalignment("right")


# ---------------------------------------------------------------- walidacja


def _require_column(frame: pd.DataFrame, column: str | None, role: str) -> pd.Series:
    if not column:
        raise ChartError(f"Nie wybrano kolumny ({role}). Wybierz kolumnę z listy.")
    if column not in frame.columns:
        raise ChartError(f"Kolumna '{column}' nie istnieje w bieżących danych.")
    return frame[column]


def numeric_values(frame: pd.DataFrame, column: str | None, role: str = "oś") -> pd.Series:
    """Zwraca niepuste wartości kolumny liczbowej albo zgłasza ChartError z podpowiedzią."""
    series = _require_column(frame, column, role)
    kind = column_kind(series)
    if kind != "numeric":
        hint = ""
        tokens = invalid_numeric_tokens(frame[[column]]).get(column)
        if tokens:
            examples = ", ".join(f"'{t}'" for t in list(tokens)[:3])
            hint = f" Zawiera nieliczbowe wpisy ({examples}) — najpierw wykonaj konwersję typów/czyszczenie."
        raise ChartError(
            f"Kolumna '{column}' nie jest liczbowa (typ: {kind}) i nie może być użyta jako {role}.{hint}"
        )
    values = series.dropna()
    if len(values) < 2:
        raise ChartError(f"Kolumna '{column}' ma mniej niż 2 wartości — brak danych do wykresu.")
    if values.nunique() < 2:
        raise ChartError(
            f"Kolumna '{column}' jest stała (jedyna wartość: {_fmt_num(float(values.iloc[0]))}) — "
            "wykres nie pokaże żadnej zmienności. Wybierz inną kolumnę."
        )
    return values


def category_values(frame: pd.DataFrame, column: str | None, x_bins: int | None = None) -> pd.Series:
    """Zwraca niepuste etykiety kategorii (kolumna tekstowa/logiczna albo przedziały liczbowe)."""
    series = _require_column(frame, column, "kategorie")
    kind = column_kind(series)
    values = series.dropna()

    if x_bins is not None:
        if kind != "numeric":
            raise ChartError(f"Podział na przedziały wymaga kolumny liczbowej, a '{column}' jest typu {kind}.")
        if not isinstance(x_bins, int) or isinstance(x_bins, bool) or not 2 <= x_bins <= MAX_CATEGORIES:
            raise ChartError(f"Liczba przedziałów musi być liczbą całkowitą od 2 do {MAX_CATEGORIES}.")
        numeric_values(frame, column, "kategorie")  # odrzuca kolumnę stałą
        binned = pd.qcut(values, q=x_bins, duplicates="drop")
        edges = [float(values.min())] + [iv.right for iv in binned.cat.categories]  # qcut poszerza 1. przedział
        labels = [f"{_fmt_num(low)}–{_fmt_num(high)}" for low, high in zip(edges[:-1], edges[1:])]
        return binned.cat.rename_categories(labels)

    if kind == "numeric":
        unique = np.sort(values.unique())
        if len(unique) < 2:
            raise ChartError(f"Kolumna '{column}' jest stała — nie da się na jej podstawie utworzyć grup.")
        if len(unique) > MAX_CATEGORIES:
            raise ChartError(
                f"Kolumna liczbowa '{column}' ma {len(unique)} różnych wartości — za dużo kategorii. "
                "Ustaw podział na przedziały (np. 5) albo wybierz histogram."
            )
        labels = [_fmt_num(float(v)) for v in unique]
        mapping = dict(zip(unique, labels))
        return pd.Series(pd.Categorical(values.map(mapping), categories=labels, ordered=True), index=values.index)

    if kind == "bool":
        values = values.map({True: "tak", False: "nie"})
    values = values.astype(str)
    if values.nunique() > MAX_CATEGORIES:
        top = values.value_counts().index[: MAX_CATEGORIES - 1]
        values = values.where(values.isin(top), "Inne")
    if values.nunique() < 2:
        only = values.iloc[0] if len(values) else "—"
        raise ChartError(f"Kolumna '{column}' ma tylko jedną kategorię ('{only}') — porównanie jest niemożliwe.")
    return values


def _trim(values: pd.Series, quantile: float | None) -> tuple[pd.Series, int]:
    if quantile is None:
        return values, 0
    if not 0 < quantile < 0.5:
        raise ChartError("Przycięcie widoku musi być w przedziale (0; 0,5), np. 0,01 = percentyle 1–99.")
    low, high = values.quantile([quantile, 1 - quantile])
    shown = values[(values >= low) & (values <= high)]
    return shown, len(values) - len(shown)


def _trim_note(hidden: int, quantile: float | None) -> str:
    if not hidden or quantile is None:
        return ""
    return (
        f"; widok przycięty do percentyli {quantile * 100:g}–{(1 - quantile) * 100:g} "
        f"(poza widokiem: {_fmt_int(hidden)})"
    )


# ---------------------------------------------------------------- dane do wykresów


def bar_values(frame: pd.DataFrame, spec: ChartSpec) -> pd.Series:
    """Wysokości słupków: liczność kategorii albo agregat kolumny ``y`` w kategoriach."""
    if spec.agg not in AGGREGATIONS:
        raise ChartError(f"Nieznana agregacja {spec.agg!r}. Dozwolone: {', '.join(AGGREGATIONS)}.")
    categories = category_values(frame, spec.x, spec.x_bins)
    is_ordered = isinstance(categories.dtype, pd.CategoricalDtype)
    if spec.agg == "count":
        return categories.value_counts(sort=not is_ordered)
    if not spec.y:
        raise ChartError(f"Agregacja '{spec.agg}' wymaga wskazania kolumny liczbowej Y.")
    values = numeric_values(frame, spec.y, "wartość słupka")
    joined = pd.DataFrame({"category": categories, "value": values}).dropna()
    return joined.groupby("category", observed=True)["value"].agg(spec.agg)


def as_numeric_view(frame: pd.DataFrame) -> pd.DataFrame:
    """Kopia danych surowych z kolumnami „prawie liczbowymi” zamienionymi na liczby.

    Służy wyłącznie do wykresów „przed czyszczeniem” — bez tego kolumna z jednym wpisem
    ``'?'`` byłaby tekstowa i nie dałoby się jej narysować."""
    view = frame.copy()
    for column in invalid_numeric_tokens(frame):
        view[column] = pd.to_numeric(view[column], errors="coerce")
    return view


# ---------------------------------------------------------------- rysowanie


def _auto_bins(values: pd.Series) -> int:
    edges = np.histogram_bin_edges(values.to_numpy(dtype=float), bins="auto")
    return int(min(max(len(edges) - 1, 10), 60))


def _draw_histogram(ax: Axes, frame: pd.DataFrame, spec: ChartSpec, color: str) -> str:
    if spec.bins is not None and (not isinstance(spec.bins, int) or spec.bins < 2):
        raise ChartError("Liczba przedziałów histogramu musi być liczbą całkowitą ≥ 2.")
    values = numeric_values(frame, spec.x, "oś X histogramu")
    shown, hidden = _trim(values, spec.trim_quantile)
    ax.hist(shown, bins=spec.bins or _auto_bins(shown), color=color, edgecolor=SURFACE, linewidth=0.6)
    ax.set_xlabel(axis_label(spec.x))
    ax.set_ylabel("Liczba rekordów")
    return f"n = {_fmt_int(len(shown))}{_trim_note(hidden, spec.trim_quantile)}"


def _hue_groups(frame: pd.DataFrame, column: str) -> pd.Series:
    labels = category_values(frame, column)
    if labels.nunique() > MAX_HUE_CATEGORIES:
        raise ChartError(
            f"Kolor może rozróżniać najwyżej {MAX_HUE_CATEGORIES} kategorie, a '{column}' ma "
            f"{labels.nunique()}. Użyj wykresu pudełkowego lub słupkowego z grupowaniem."
        )
    return labels.astype(str)


def _draw_scatter(ax: Axes, frame: pd.DataFrame, spec: ChartSpec, color: str) -> str:
    numeric_values(frame, spec.x, "oś X")
    numeric_values(frame, spec.y, "oś Y")
    if spec.x == spec.y:
        raise ChartError("Oś X i oś Y muszą być różnymi kolumnami.")
    data = frame[[spec.x, spec.y]].dropna().rename(columns={spec.x: "x", spec.y: "y"})
    hidden = 0
    if spec.trim_quantile is not None:
        shown_x, _ = _trim(data["x"], spec.trim_quantile)
        shown_y, _ = _trim(data["y"], spec.trim_quantile)
        keep = data.index.isin(shown_x.index) & data.index.isin(shown_y.index)
        hidden, data = int((~keep).sum()), data[keep]
    if len(data) < 2:
        raise ChartError("Za mało rekordów z wartościami w obu kolumnach, by narysować wykres punktowy.")

    dense = len(data) > 2000
    style = {"s": 5 if dense else 20, "alpha": 0.3 if dense else 0.8, "linewidths": 0, "rasterized": dense}
    if spec.hue:
        groups = _hue_groups(frame.loc[data.index], spec.hue)
        for slot, name in enumerate(sorted(groups.unique())):
            idx = groups.index[groups == name]
            ax.scatter(data.loc[idx, "x"], data.loc[idx, "y"], color=SERIES[slot], label=name, **style)
        legend = ax.legend(title=short_label(spec.hue), markerscale=2.5 if dense else 1)
        for handle in legend.legend_handles:
            handle.set_alpha(1)
    else:
        ax.scatter(data["x"], data["y"], color=color, **style)
    ax.grid(True, axis="both")
    ax.set_xlabel(axis_label(spec.x))
    ax.set_ylabel(axis_label(spec.y))
    r = data["x"].corr(data["y"])
    return f"n = {_fmt_int(len(data))}; r Pearsona = {r:.2f}{_trim_note(hidden, spec.trim_quantile)}"


def _draw_box(ax: Axes, frame: pd.DataFrame, spec: ChartSpec, color: str) -> str:
    values = numeric_values(frame, spec.y, "wartości wykresu pudełkowego")
    style = {
        "color": color, "saturation": 1, "linewidth": 1, "linecolor": INK_SECONDARY, "fliersize": 2,
        "flierprops": {"marker": "o", "markerfacecolor": MUTED, "markeredgecolor": "none", "alpha": 0.5},
        "medianprops": {"color": INK, "linewidth": 1.6},
    }
    if spec.x:
        if spec.x == spec.y:
            raise ChartError("Kolumna grupująca musi być inna niż kolumna wartości.")
        groups = category_values(frame, spec.x, spec.x_bins)
        data = pd.DataFrame({"group": groups, "value": values}).dropna()
        order = list(groups.cat.categories) if isinstance(groups.dtype, pd.CategoricalDtype) else sorted(groups.unique())
        sns.boxplot(data=data, x="group", y="value", order=order, ax=ax, **style)
        ax.set_xlabel(axis_label(spec.x) + (" — przedziały kwantylowe" if spec.x_bins else ""))
        _rotate_long_labels(ax, [str(o) for o in order])
        n = len(data)
    else:
        sns.boxplot(y=values, ax=ax, width=0.35, **style)
        ax.set_xlabel("")
        n = len(values)
    ax.set_ylabel(axis_label(spec.y))
    return f"n = {_fmt_int(n)}; pudełko = kwartyle Q1–Q3, wąsy = 1,5·IQR, punkty = obserwacje odstające"


def _draw_bar(ax: Axes, frame: pd.DataFrame, spec: ChartSpec, color: str) -> str:
    heights = bar_values(frame, spec)
    labels = [str(i) for i in heights.index]
    positions = np.arange(len(heights))
    ax.bar(positions, heights.to_numpy(dtype=float), color=color, edgecolor=SURFACE, linewidth=1.5, width=0.8)
    ax.set_xticks(positions, labels)
    _rotate_long_labels(ax, labels)
    ax.set_xlabel(axis_label(spec.x) + (" — przedziały kwantylowe" if spec.x_bins else ""))
    ax.set_ylabel("Liczba rekordów" if spec.agg == "count" else f"{AGG_NAMES[spec.agg]}: {axis_label(spec.y)}")
    return f"{len(heights)} grup" + ("" if spec.agg == "count" else f"; n = {_fmt_int(int(frame[spec.y].notna().sum()))}")


DRAWERS: dict[str, Callable[[Axes, pd.DataFrame, ChartSpec, str], str]] = {
    "histogram": _draw_histogram,
    "scatter": _draw_scatter,
    "box": _draw_box,
    "bar": _draw_bar,
}


def default_title(spec: ChartSpec) -> str:
    if spec.title:
        return spec.title
    if spec.kind == "histogram":
        return f"Rozkład: {short_label(spec.x or '')}"
    if spec.kind == "scatter":
        return f"{short_label(spec.y or '')} a {short_label(spec.x or '')}"
    if spec.kind == "box":
        base = f"Rozkład: {short_label(spec.y or '')}"
        return f"{base} w grupach: {short_label(spec.x)}" if spec.x else base
    if spec.agg == "count":
        return f"Liczba rekordów w grupach: {short_label(spec.x or '')}"
    return f"{AGG_NAMES[spec.agg]}: {short_label(spec.y or '')} w grupach: {short_label(spec.x or '')}"


def validate_spec(spec: ChartSpec) -> None:
    """Sprawdza kompletność parametrów niezależnie od danych."""
    if spec.kind not in CHART_KINDS:
        raise ChartError(f"Nieznany rodzaj wykresu {spec.kind!r}. Dostępne: {', '.join(CHART_KINDS)}.")
    required = {"histogram": ("x",), "scatter": ("x", "y"), "box": ("y",), "bar": ("x",)}[spec.kind]
    missing = [field for field in required if not getattr(spec, field)]
    if missing:
        roles = {"x": "X", "y": "Y"}
        raise ChartError(
            f"{CHART_NAMES[spec.kind].capitalize()} wymaga wybrania kolumny: {', '.join(roles[m] for m in missing)}."
        )


def _new_figure(width: float, height: float) -> Figure:
    return Figure(figsize=(width, height), dpi=100, layout="constrained")


def build_chart(frame: pd.DataFrame, spec: ChartSpec, color: str = COLOR_AFTER) -> Figure:
    """Buduje pojedynczy wykres na podstawie parametrów. Dane wejściowe nie są modyfikowane."""
    validate_spec(spec)
    with mpl.rc_context(STYLE):
        fig = _new_figure(8, 4.8)
        ax = fig.add_subplot()
        subtitle = DRAWERS[spec.kind](ax, frame, spec, color)
        _set_titles(ax, default_title(spec), subtitle)
    return fig


def comparison_figure(before: pd.DataFrame, after: pd.DataFrame, spec: ChartSpec) -> Figure:
    """Ten sam wykres dla danych przed i po czyszczeniu — dwa panele obok siebie."""
    validate_spec(spec)
    with mpl.rc_context(STYLE):
        fig = _new_figure(13, 5)
        fig.suptitle(default_title(spec), x=0.01, ha="left", fontsize=13, fontweight="semibold", color=INK)
        panels = fig.subplots(1, 2)
        for ax, frame, color, name in (
            (panels[0], before, COLOR_BEFORE, "Przed czyszczeniem"),
            (panels[1], after, COLOR_AFTER, "Po czyszczeniu"),
        ):
            subtitle = DRAWERS[spec.kind](ax, frame, spec, color)
            _set_titles(ax, name, subtitle)
    return fig


def quality_comparison_figure(before: pd.Series, after: pd.Series, title: str, ylabel: str) -> Figure:
    """Słupki pogrupowane: liczba problemów w każdej kolumnie przed i po czyszczeniu."""
    columns = list(before.index)
    after = after.reindex(columns).fillna(0)
    positions = np.arange(len(columns))
    width = 0.4
    with mpl.rc_context(STYLE):
        fig = _new_figure(11, 4.8)
        ax = fig.add_subplot()
        ax.bar(positions - width / 2, before.to_numpy(dtype=float), width, color=COLOR_BEFORE,
               edgecolor=SURFACE, linewidth=1.5, label="Przed czyszczeniem")
        ax.bar(positions + width / 2, after.to_numpy(dtype=float), width, color=COLOR_AFTER,
               edgecolor=SURFACE, linewidth=1.5, label="Po czyszczeniu")
        for position, value in zip(positions, after.to_numpy()):
            if value == 0:  # słupek zerowej wysokości byłby niewidoczny
                ax.annotate("0", (position + width / 2, 0), xytext=(0, 3), textcoords="offset points",
                            ha="center", va="bottom", fontsize=8, color=INK_SECONDARY)
        ax.set_xticks(positions, [short_label(c) for c in columns])
        _rotate_long_labels(ax, [short_label(c) for c in columns])
        ax.set_ylabel(ylabel)
        ax.legend(loc="upper right")
        subtitle = f"razem przed: {_fmt_int(int(before.sum()))}, po: {_fmt_int(int(after.sum()))}"
        _set_titles(ax, title, subtitle)
    return fig


# ---------------------------------------------------------------- korelacja


def _draw_heatmap(ax: Axes, matrix: pd.DataFrame, colorbar: bool, cbar_ax: Axes | None = None) -> None:
    # Tylko dolny trójkąt bez przekątnej (r = 1 dla zmiennej z samą sobą nic nie wnosi).
    lower = matrix.iloc[1:, :-1]
    mask = np.triu(np.ones_like(lower, dtype=bool), k=1)
    sns.heatmap(
        lower, mask=mask, ax=ax, cmap=DIVERGING, vmin=-1, vmax=1, center=0, annot=True, fmt=".2f",
        annot_kws={"fontsize": 8}, square=True, linewidths=1.5, linecolor=SURFACE,
        cbar=colorbar, cbar_ax=cbar_ax, cbar_kws={"label": "współczynnik korelacji"} if colorbar else None,
    )
    ax.grid(False)
    ax.tick_params(length=0)
    for tick in ax.get_xticklabels():
        tick.set_rotation(40)
        tick.set_horizontalalignment("right")


def correlation_heatmap(frame: pd.DataFrame, method: CorrelationMethod = "pearson", title: str | None = None) -> Figure:
    matrix = correlation_matrix(frame, method)
    with mpl.rc_context(STYLE):
        fig = _new_figure(7.5, 6.5)
        ax = fig.add_subplot()
        _draw_heatmap(ax, matrix, colorbar=True)
        _set_titles(ax, title or f"Korelacja {METHOD_NAMES[method]}", f"n = {_fmt_int(len(frame))}; korelacja ≠ przyczynowość")
    return fig


def correlation_comparison_figure(
    before: pd.DataFrame, after: pd.DataFrame, method: CorrelationMethod = "pearson"
) -> Figure:
    """Macierze korelacji przed i po czyszczeniu ze wspólną skalą kolorów."""
    with mpl.rc_context(STYLE):
        fig = _new_figure(14, 6.5)
        fig.suptitle(
            f"Korelacja {METHOD_NAMES[method]} przed i po czyszczeniu (korelacja ≠ przyczynowość)",
            x=0.01, ha="left", fontsize=13, fontweight="semibold", color=INK,
        )
        left, right, cbar_ax = fig.subplots(1, 3, width_ratios=[1, 1, 0.04])
        for ax, frame, name in ((left, before, "Przed czyszczeniem"), (right, after, "Po czyszczeniu")):
            matrix = correlation_matrix(frame, method)
            _draw_heatmap(ax, matrix, colorbar=ax is right, cbar_ax=cbar_ax if ax is right else None)
            _set_titles(ax, name, f"n = {_fmt_int(len(frame))}")
    return fig


# ---------------------------------------------------------------- eksport


def save_figure(fig: Figure, path: str | Path, dpi: int = 150) -> Path:
    """Zapis wykresu do PNG, PDF lub SVG (format wynika z rozszerzenia)."""
    path = Path(path)
    if path.suffix.lower() not in EXPORT_FORMATS:
        raise ChartError(
            f"Nieobsługiwany format '{path.suffix or '(brak)'}'. Wybierz: {', '.join(EXPORT_FORMATS)}."
        )
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, dpi=dpi)
    except OSError as exc:
        raise OSError(
            f"Nie można zapisać wykresu {path}: {exc}. Wybierz inny katalog lub zamknij plik w innym programie."
        ) from exc
    return path


# ---------------------------------------------------------------- pomoc dla GUI


def valid_columns(frame: pd.DataFrame, kind: ChartKind, role: Literal["x", "y", "hue"]) -> list[str]:
    """Kolumny, które przejdą walidację w danej roli — do dynamicznych list w GUI (Lab. 8)."""
    def check(column: str) -> None:
        if kind == "histogram" or (kind == "scatter" and role in ("x", "y")) or (kind in ("box",) and role == "y"):
            numeric_values(frame, column)
        elif kind == "scatter" and role == "hue":
            _hue_groups(frame, column)
        elif role == "x" and kind in ("box", "bar"):
            if column_kind(frame[column]) == "numeric" and frame[column].nunique() > MAX_CATEGORIES:
                numeric_values(frame, column)  # zadziała z podziałem na przedziały
            else:
                category_values(frame, column)
        elif kind == "bar" and role == "y":
            numeric_values(frame, column)

    result = []
    for column in frame.columns:
        try:
            check(column)
        except ChartError:
            continue
        result.append(column)
    return result
