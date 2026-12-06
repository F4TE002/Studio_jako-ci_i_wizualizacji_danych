"""Lab. 9 — eksport z aplikacji: CSV da się ponownie wczytać, PNG/PDF/SVG otworzyć,
błąd zapisu kończy się czytelnym komunikatem (a nie zamknięciem programu)."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import pandas as pd
import pytest
from matplotlib.image import imread

from studio.gui.controller import AppController, ParameterError
from studio.visualization import ChartSpec

from .conftest import CONFIG_PATH


@pytest.fixture
def cleaned(test_data) -> AppController:
    controller = AppController(cleaning_config=CONFIG_PATH)
    controller.load_csv(test_data / "quality_problems.csv")
    controller.run_config_pipeline()
    return controller


def test_exported_csv_reloads_with_same_content(cleaned, tmp_path):
    result = cleaned.export_cleaned_csv(tmp_path / "cleaned.csv")
    expected = cleaned.frame()
    assert (result.rows, result.columns) == expected.shape

    other = AppController()  # ponowny odczyt w nowej, niezależnej sesji
    other.load_csv(result.path)
    reloaded = other.frame()
    assert list(reloaded.columns) == list(expected.columns)
    for column in expected.select_dtypes("number").columns:
        assert reloaded[column].tolist() == pytest.approx(expected[column].tolist())
    assert reloaded.isna().sum().sum() == 0


def test_report_md_and_audit_csv(cleaned, tmp_path):
    report = cleaned.export_report(tmp_path / "raport.md").read_text(encoding="utf-8")
    assert report.startswith("# Raport zmian")
    assert "Dziennik operacji" in report and "rows_before" in report

    audit = pd.read_csv(cleaned.export_report(tmp_path / "dziennik.csv"))
    assert len(audit) == len(cleaned.audit_log())
    assert {"operation", "params", "rows_before", "rows_after"} <= set(audit.columns)


@pytest.mark.parametrize("suffix", [".png", ".pdf", ".svg"])
def test_exported_chart_can_be_opened(cleaned, tmp_path, suffix):
    spec = ChartSpec("histogram", x="price")
    path = cleaned.export_chart(spec, tmp_path / f"wykres{suffix}")
    if suffix == ".png":
        image = imread(path)  # prawdziwe otwarcie obrazu, nie tylko sprawdzenie nagłówka
        assert image.shape[0] > 100 and image.shape[1] > 100
    elif suffix == ".pdf":
        data = path.read_bytes()
        assert data.startswith(b"%PDF") and b"%%EOF" in data[-64:]
    else:
        root = ET.parse(path).getroot()  # poprawny XML z elementem <svg>
        assert root.tag.endswith("svg")


def test_write_error_gives_message_with_hint(cleaned, tmp_path):
    blocked = tmp_path / "zajety.csv"
    blocked.mkdir()  # katalog o nazwie pliku — zapis musi się nie udać
    with pytest.raises(OSError, match="Nie można zapisać.*inny katalog"):
        cleaned.export_cleaned_csv(blocked)
    with pytest.raises(OSError, match="Nie można zapisać"):
        cleaned.export_report(tmp_path / "zajety.csv")
    assert len(cleaned.frame()) > 0  # sesja nienaruszona


@pytest.mark.parametrize(
    "call, message",
    [
        (lambda c, d: c.export_cleaned_csv(d / "dane.xlsx"), "Dozwolone: .csv"),
        (lambda c, d: c.export_report(d / "raport.txt"), ".md, .csv"),
        (lambda c, d: c.export_chart(ChartSpec("histogram", x="price"), d / "w.jpg"), ".png, .pdf, .svg"),
        (lambda c, d: c.export_cleaned_csv(""), "Nie podano"),
    ],
)
def test_wrong_export_name_is_rejected(cleaned, tmp_path, call, message):
    with pytest.raises(ParameterError, match=message):
        call(cleaned, tmp_path)
    assert not any(tmp_path.iterdir())  # nic nie zapisano
