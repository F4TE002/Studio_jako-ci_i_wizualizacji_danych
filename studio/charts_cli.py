"""Kamień milowy Lab. 7: zestaw wykresów przed/po czyszczeniu + analiza korelacji.

Użycie::

    python -m studio.charts_cli data/raw/california_housing_projekt2.csv
    python -m studio.charts_cli dane.csv --charts config/charts_config.json --out output/charts

Skrypt wczytuje dane, wykonuje pipeline czyszczenia z Lab. 6 (w pamięci, deterministycznie),
a następnie rysuje wykresy z pliku konfiguracji i zapisuje raport korelacji.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, fields
from pathlib import Path
from typing import Any

import pandas as pd

from studio.correlation import (
    CAUSALITY_NOTE,
    CORRELATION_METHODS,
    METHOD_NAMES,
    CorrelationError,
    compare_pairs,
    correlation_matrix,
    correlation_pairs,
    interpret_pair,
)
from studio.loading import CsvLoadError
from studio.pipeline import ConfigError, load_config, run_pipeline
from studio.profiling import invalid_numeric_tokens
from studio.quality import QualityRule
from studio.report import markdown_table
from studio.session import DataSession
from studio.visualization import (
    EXPORT_FORMATS,
    ChartError,
    ChartSpec,
    as_numeric_view,
    build_chart,
    comparison_figure,
    correlation_comparison_figure,
    correlation_heatmap,
    quality_comparison_figure,
    save_figure,
)

DEFAULT_CLEANING_CONFIG = Path("config/cleaning_config.json")
DEFAULT_CHARTS_CONFIG = Path("config/charts_config.json")
DEFAULT_OUTPUT = Path("output/charts")
SPEC_FIELDS = {f.name for f in fields(ChartSpec)}


@dataclass(frozen=True)
class NamedChart:
    name: str
    spec: ChartSpec
    compare: bool


@dataclass(frozen=True)
class ChartsConfig:
    charts: tuple[NamedChart, ...]
    formats: tuple[str, ...]
    correlation_methods: tuple[str, ...]


def parse_charts_config(data: dict[str, Any]) -> ChartsConfig:
    formats = tuple(data.get("formats", [".png", ".svg"]))
    bad_formats = [f for f in formats if f not in EXPORT_FORMATS]
    if bad_formats:
        raise ConfigError(f"Nieobsługiwane formaty: {bad_formats}. Dozwolone: {EXPORT_FORMATS}.")
    methods = tuple(data.get("correlation_methods", ["pearson"]))
    bad_methods = [m for m in methods if m not in CORRELATION_METHODS]
    if bad_methods:
        raise ConfigError(f"Nieznane metody korelacji: {bad_methods}. Dozwolone: {CORRELATION_METHODS}.")

    charts = []
    for i, item in enumerate(data.get("charts", []), start=1):
        item = dict(item)
        name = item.pop("name", f"wykres_{i}")
        compare = bool(item.pop("compare", False))
        unknown = set(item) - SPEC_FIELDS
        if unknown:
            raise ConfigError(f"charts[{i}] ({name}): nieznane pola {sorted(unknown)}.")
        if "kind" not in item:
            raise ConfigError(f"charts[{i}] ({name}): brak pola 'kind'.")
        charts.append(NamedChart(name, ChartSpec(**item), compare))
    return ChartsConfig(tuple(charts), formats, methods)


def load_charts_config(path: str | Path) -> ChartsConfig:
    path = Path(path)
    try:
        return parse_charts_config(json.loads(path.read_text(encoding="utf-8")))
    except FileNotFoundError as exc:
        raise ConfigError(f"Nie znaleziono pliku konfiguracji wykresów: {path}.") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Błąd składni JSON w {path.name}: {exc}.") from exc


def problem_counts(frame: pd.DataFrame, columns: list[str], rules: list[QualityRule]) -> pd.Series:
    """Liczba problematycznych komórek w kolumnach: braki + nieliczbowe tokeny + naruszenia reguł."""
    counts = frame.reindex(columns=columns).isna().sum()
    for column, tokens in invalid_numeric_tokens(frame).items():
        if column in counts.index:
            counts[column] += sum(tokens.values())
    for rule in rules:
        if rule.column in counts.index and rule.column in frame.columns:
            counts[rule.column] += int(rule.violation_mask(frame).sum())
    return counts


def correlation_report(before: pd.DataFrame, after: pd.DataFrame, methods: tuple[str, ...]) -> str:
    """Raport Markdown: zmiana korelacji przed/po, siła zależności i neutralne opisy."""
    lines = ["# Analiza korelacji — przed i po czyszczeniu", "", f"> **Uwaga:** {CAUSALITY_NOTE}", ""]
    for method in methods:
        name = METHOD_NAMES[method]
        try:
            before_m = correlation_matrix(before, method)  # type: ignore[arg-type]
            after_m = correlation_matrix(after, method)  # type: ignore[arg-type]
        except CorrelationError as exc:
            lines += [f"## Korelacja {name}", f"_Pominięto: {exc}_", ""]
            continue
        table = compare_pairs(before_m, after_m).head(10).round({"r_przed": 2, "r_po": 2, "zmiana": 2})
        lines += [
            f"## Korelacja {name} — 10 najsilniejszych par (po czyszczeniu)",
            markdown_table(table, index=False),
            "",
        ]
    pairs = correlation_pairs(correlation_matrix(after, "pearson"))
    notable = pairs[pairs["abs_r"] >= 0.2].head(6)
    lines += ["## Opisy najważniejszych par (Pearson, dane oczyszczone)", ""]
    lines += [f"- {interpret_pair(row.var_1, row.var_2, row.r)}" for row in notable.itertuples()]
    lines += [
        "",
        "## Jak czytać",
        "- Skala siły |r|: < 0,2 bardzo słaba, 0,2–0,4 słaba, 0,4–0,6 umiarkowana, "
        "0,6–0,8 silna, ≥ 0,8 bardzo silna.",
        "- Pearson mierzy zależność **liniową** i jest wrażliwy na wartości skrajne; "
        "Spearman (rangowy) mierzy zależność monotoniczną i jest na nie odporny.",
        "- Duża różnica r przed/po oznacza, że wynik był zniekształcony błędnymi danymi.",
        "",
    ]
    return "\n".join(lines)


def _save(fig, out: Path, name: str, formats: tuple[str, ...]) -> list[Path]:
    return [save_figure(fig, out / f"{name}{fmt}") for fmt in formats]


def run(args: argparse.Namespace) -> list[Path]:
    cleaning = load_config(args.config)
    charts = load_charts_config(args.charts)
    session = DataSession.from_csv(args.input)
    result = run_pipeline(session, cleaning)
    before, after = as_numeric_view(session.raw), session.current
    out: Path = args.out
    written: list[Path] = []
    warnings: list[str] = []

    for chart in charts.charts:
        try:
            fig = comparison_figure(before, after, chart.spec) if chart.compare else build_chart(after, chart.spec)
        except ChartError as exc:
            warnings.append(f"{chart.name}: pominięto — {exc}")
            continue
        written += _save(fig, out, chart.name, charts.formats)

    columns = list(session.raw.columns)
    quality = quality_comparison_figure(
        problem_counts(session.raw, columns, result.applicable_rules),
        problem_counts(after, columns, result.applicable_rules),
        title="Problematyczne komórki w kolumnach: braki, błędne wpisy, wartości spoza zakresu",
        ylabel="Liczba komórek",
    )
    written += _save(quality, out, "bar_quality_before_after", charts.formats)

    for method in charts.correlation_methods:
        try:
            written += _save(correlation_comparison_figure(before, after, method), out,  # type: ignore[arg-type]
                             f"corr_{method}_before_after", charts.formats)
            written += _save(correlation_heatmap(after, method), out, f"corr_{method}", charts.formats)  # type: ignore[arg-type]
        except CorrelationError as exc:
            warnings.append(f"korelacja {method}: pominięto — {exc}")

    report_path = out / "correlation_report.md"
    report_path.write_text(correlation_report(before, after, charts.correlation_methods), encoding="utf-8")
    written.append(report_path)

    print(f"Dane: {len(session.raw)} rekordów surowych → {len(after)} po czyszczeniu")
    print(f"Zapisano {len(written)} plików w {out}:")
    for path in written:
        print(f"  {path.name}")
    for warning in warnings:
        print(f"  ! {warning}")
    return written


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Wykresy przed/po czyszczeniu i korelacja (Lab. 7).")
    parser.add_argument("input", type=Path, help="plik CSV do analizy")
    parser.add_argument("--config", type=Path, default=DEFAULT_CLEANING_CONFIG, help="reguły czyszczenia (JSON)")
    parser.add_argument("--charts", type=Path, default=DEFAULT_CHARTS_CONFIG, help="zestaw wykresów (JSON)")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT, help="katalog wynikowy")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = parse_args(argv)
    try:
        run(args)
    except (CsvLoadError, ConfigError, ChartError, CorrelationError, ValueError, OSError) as exc:
        print(f"BŁĄD: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
