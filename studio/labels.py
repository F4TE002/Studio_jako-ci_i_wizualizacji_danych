"""Czytelne nazwy kolumn do tytułów i opisów osi.

Dla znanych kolumn California Housing (oba warianty nazw) zwracamy polską nazwę z jednostką;
dla pozostałych — nazwę kolumny bez zmian, więc aplikacja działa z dowolnym CSV.
"""

from __future__ import annotations

# kolumna → (krótka nazwa do tytułu, opis osi z jednostką)
COLUMN_LABELS: dict[str, tuple[str, str]] = {
    # wariant scikit-learn (zbiór referencyjny)
    "MedInc": ("Mediana dochodu", "Mediana dochodu [×10 000 USD]"),
    "HouseAge": ("Wiek budynków", "Mediana wieku budynków [lata]"),
    "AveRooms": ("Liczba pokoi", "Średnia liczba pokoi na gospodarstwo"),
    "AveBedrms": ("Liczba sypialni", "Średnia liczba sypialni na gospodarstwo"),
    "Population": ("Populacja", "Populacja obszaru [osoby]"),
    "AveOccup": ("Osoby w gospodarstwie", "Średnia liczba osób w gospodarstwie"),
    "Latitude": ("Szerokość geograficzna", "Szerokość geograficzna [°N]"),
    "Longitude": ("Długość geograficzna", "Długość geograficzna [°E]"),
    "MedHouseVal": ("Wartość domu", "Mediana wartości domu [×100 000 USD]"),
    # wariant Kaggle (zbiór demonstracyjny)
    "median_income": ("Mediana dochodu", "Mediana dochodu [×10 000 USD]"),
    "housing_median_age": ("Wiek budynków", "Mediana wieku budynków [lata]"),
    "total_rooms": ("Liczba pokoi", "Łączna liczba pokoi w obszarze"),
    "total_bedrooms": ("Liczba sypialni", "Łączna liczba sypialni w obszarze"),
    "population": ("Populacja", "Populacja obszaru [osoby]"),
    "households": ("Gospodarstwa", "Liczba gospodarstw domowych"),
    "latitude": ("Szerokość geograficzna", "Szerokość geograficzna [°N]"),
    "longitude": ("Długość geograficzna", "Długość geograficzna [°E]"),
    "median_house_value": ("Wartość domu", "Mediana wartości domu [USD]"),
    "ocean_proximity": ("Położenie względem oceanu", "Położenie względem oceanu"),
}

FLAG_SUFFIXES = {"_outlier_iqr": "outlier IQR", "_out_of_range": "poza zakresem", "_invalid_category": "błędna kategoria"}


def _flag_label(column: str) -> str | None:
    for suffix, description in FLAG_SUFFIXES.items():
        if column.endswith(suffix):
            return f"{short_label(column[: -len(suffix)])} — {description}"
    return None


def short_label(column: str) -> str:
    if column in COLUMN_LABELS:
        return COLUMN_LABELS[column][0]
    return _flag_label(column) or column


def axis_label(column: str) -> str:
    if column in COLUMN_LABELS:
        return COLUMN_LABELS[column][1]
    return _flag_label(column) or column
