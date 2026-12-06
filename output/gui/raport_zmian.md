# Raport zmian — sesja aplikacji

## 1. Źródło
- Plik wejściowy: `data/raw/california_housing_projekt2.csv` — separator: przecinek, kodowanie: `utf-8-sig`, pominięte wadliwe wiersze: 0

## 2. Podsumowanie przed / po
| miara | przed | po |
|---|---|---|
| Liczba rekordów | 20840 | 20504 |
| Liczba kolumn | 9 | 15 |
| Braki (komórki) | 1080 | 0 |
| Pełne duplikaty | 200 | 0 |
| Błędne tokeny w kolumnach liczbowych | 24 | 0 |

## 3. Dziennik operacji (ślad zmian)
Każdy wiersz to jedna operacja wykonana w aplikacji, z parametrami i liczbą rekordów przed i po. Kolumna `unrelated_columns_unchanged` potwierdza, że operacja nie zmieniła kolumn spoza swojego zakresu.

| step | timestamp | operation | columns | params | rows_before | rows_after | rows_affected | cells_changed | unrelated_columns_unchanged |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 2026-12-06T17:53:18 | usunięcie duplikatów |  | subset=wszystkie kolumny; keep=first; removed_rows=200 | 20840 | 20640 | 200 | 0 | tak |
| 2 | 2026-12-06T17:53:18 | konwersja na liczby | MedInc | invalid_tokens={'--': 1, 'do sprawdzenia': 1, '?': 1, 'error': 1, 'nieznane': 1, 'brak': 1} | 20640 | 20640 | 6 | 6 | tak |
| 3 | 2026-12-06T17:53:18 | konwersja na liczby | HouseAge | invalid_tokens={'brak': 1, 'error': 1, '--': 1, 'do sprawdzenia': 1, 'nieznane': 1, '?': 1} | 20640 | 20640 | 6 | 6 | tak |
| 4 | 2026-12-06T17:53:18 | konwersja na liczby | Population | invalid_tokens={'do sprawdzenia': 1, '?': 1, 'error': 1, 'brak': 1, 'nieznane': 1, '--': 1} | 20640 | 20640 | 6 | 6 | tak |
| 5 | 2026-12-06T17:53:18 | konwersja na liczby | MedHouseVal | invalid_tokens={'?': 1, 'do sprawdzenia': 1, 'nieznane': 1, '--': 1, 'brak': 1, 'error': 1} | 20640 | 20640 | 6 | 6 | tak |
| 6 | 2026-12-06T17:53:18 | reguła zakresu | Longitude | rule=Longitude ∈ [-124.5, -114]; action=set_nan | 20640 | 20640 | 10 | 10 | tak |
| 7 | 2026-12-06T17:53:18 | reguła zakresu | Latitude | rule=Latitude ∈ [32.5, 42]; action=set_nan | 20640 | 20640 | 10 | 10 | tak |
| 8 | 2026-12-06T17:53:18 | reguła zakresu | HouseAge | rule=HouseAge ∈ [1, 52]; action=set_nan | 20640 | 20640 | 10 | 10 | tak |
| 9 | 2026-12-06T17:53:18 | reguła zakresu | MedInc | rule=MedInc ∈ [0.4999, 15.0001]; action=set_nan | 20640 | 20640 | 30 | 30 | tak |
| 10 | 2026-12-06T17:53:18 | reguła zakresu | AveRooms | rule=AveRooms ∈ [0.5, 50]; action=set_nan | 20640 | 20640 | 39 | 39 | tak |
| 11 | 2026-12-06T17:53:18 | reguła zakresu | AveBedrms | rule=AveBedrms ∈ [0.1, +∞]; action=set_nan | 20640 | 20640 | 10 | 10 | tak |
| 12 | 2026-12-06T17:53:18 | reguła zakresu | Population | rule=Population ∈ [1, +∞]; action=set_nan | 20640 | 20640 | 10 | 10 | tak |
| 13 | 2026-12-06T17:53:18 | reguła zakresu | AveOccup | rule=AveOccup ∈ [0.5, 20]; action=set_nan | 20640 | 20640 | 40 | 40 | tak |
| 14 | 2026-12-06T17:53:18 | reguła zakresu | MedHouseVal | rule=MedHouseVal ∈ [0.14999, 5.00001]; action=set_nan | 20640 | 20640 | 10 | 10 | tak |
| 15 | 2026-12-06T17:53:18 | obsługa braków | MedHouseVal | strategy=drop; removed_rows=136 | 20640 | 20504 | 136 | 0 | tak |
| 16 | 2026-12-06T17:53:18 | obsługa braków | MedInc | strategy=median; fill_value=3.536 | 20504 | 20504 | 156 | 156 | tak |
| 17 | 2026-12-06T17:53:18 | obsługa braków | HouseAge | strategy=median; fill_value=29.0 | 20504 | 20504 | 136 | 136 | tak |
| 18 | 2026-12-06T17:53:18 | obsługa braków | AveRooms | strategy=median; fill_value=5.2288557213930345 | 20504 | 20504 | 159 | 159 | tak |
| 19 | 2026-12-06T17:53:18 | obsługa braków | AveBedrms | strategy=median; fill_value=1.0487302838309502 | 20504 | 20504 | 130 | 130 | tak |
| 20 | 2026-12-06T17:53:18 | obsługa braków | Population | strategy=median; fill_value=1166.0 | 20504 | 20504 | 136 | 136 | tak |
| 21 | 2026-12-06T17:53:18 | obsługa braków | AveOccup | strategy=median; fill_value=2.8180159733394623 | 20504 | 20504 | 160 | 160 | tak |
| 22 | 2026-12-06T17:53:18 | obsługa braków | Latitude | strategy=median; fill_value=34.26 | 20504 | 20504 | 130 | 130 | tak |
| 23 | 2026-12-06T17:53:18 | obsługa braków | Longitude | strategy=median; fill_value=-118.49 | 20504 | 20504 | 130 | 130 | tak |
| 24 | 2026-12-06T17:53:18 | outliery (IQR) | MedInc, MedInc_outlier_iqr | method=IQR; factor=1.5; action=flag; lower=-0.678262; upper=7.980237 | 20504 | 20504 | 687 | 0 | tak |
| 25 | 2026-12-06T17:53:18 | outliery (IQR) | AveRooms, AveRooms_outlier_iqr | method=IQR; factor=1.5; action=flag; lower=2.049386; upper=8.437337 | 20504 | 20504 | 514 | 0 | tak |
| 26 | 2026-12-06T17:53:18 | outliery (IQR) | AveBedrms, AveBedrms_outlier_iqr | method=IQR; factor=1.5; action=flag; lower=0.867629; upper=1.237727 | 20504 | 20504 | 1425 | 0 | tak |
| 27 | 2026-12-06T17:53:18 | outliery (IQR) | Population, Population_outlier_iqr | method=IQR; factor=1.5; action=flag; lower=-606.5; upper=3117.5 | 20504 | 20504 | 1206 | 0 | tak |
| 28 | 2026-12-06T17:53:18 | outliery (IQR) | AveOccup, AveOccup_outlier_iqr | method=IQR; factor=1.5; action=flag; lower=1.172399; upper=4.538341 | 20504 | 20504 | 724 | 0 | tak |
| 29 | 2026-12-06T17:53:18 | outliery (IQR) | MedHouseVal, MedHouseVal_outlier_iqr | method=IQR; factor=1.5; action=flag; lower=-0.9805; upper=4.8235 | 20504 | 20504 | 1064 | 0 | tak |

## 4. Profil kolumn po zmianach
| column | dtype | missing | missing_pct | unique | constant |
|---|---|---|---|---|---|
| MedInc | float64 | 0 | 0 | 12794 | nie |
| HouseAge | float64 | 0 | 0 | 52 | nie |
| AveRooms | float64 | 0 | 0 | 19126 | nie |
| AveBedrms | float64 | 0 | 0 | 14090 | nie |
| Population | float64 | 0 | 0 | 3881 | nie |
| AveOccup | float64 | 0 | 0 | 18587 | nie |
| Latitude | float64 | 0 | 0 | 862 | nie |
| Longitude | float64 | 0 | 0 | 842 | nie |
| MedHouseVal | float64 | 0 | 0 | 3837 | nie |
| MedInc_outlier_iqr | bool | 0 | 0 | 2 | nie |
| AveRooms_outlier_iqr | bool | 0 | 0 | 2 | nie |
| AveBedrms_outlier_iqr | bool | 0 | 0 | 2 | nie |
| Population_outlier_iqr | bool | 0 | 0 | 2 | nie |
| AveOccup_outlier_iqr | bool | 0 | 0 | 2 | nie |
| MedHouseVal_outlier_iqr | bool | 0 | 0 | 2 | nie |

## 5. Statystyki opisowe kolumn liczbowych
| index | mean (przed) | mean (po) | std (przed) | std (po) | min (przed) | min (po) | 50% (przed) | 50% (po) | max (przed) | max (po) |
|---|---|---|---|---|---|---|---|---|---|---|
| MedInc | — | 3.867 | — | 1.89 | — | 0.4999 | — | 3.536 | — | 15 |
| HouseAge | — | 28.62 | — | 12.55 | — | 1 | — | 29 | — | 52 |
| AveRooms | 5.823 | 5.397 | 13.31 | 1.878 | -2 | 0.8462 | 5.231 | 5.229 | 553.4 | 47.52 |
| AveBedrms | 1.095 | 1.096 | 0.4746 | 0.4743 | -1 | 0.3333 | 1.049 | 1.049 | 34.07 | 34.07 |
| Population | — | 1 424.9 | — | 1 131.5 | — | 3 | — | 1 166 | — | 35 682 |
| AveOccup | 6.604 | 2.932 | 116.4 | 0.864 | -4 | 0.6923 | 2.819 | 2.818 | 4 849 | 19.31 |
| Latitude | 35.66 | 35.62 | 2.503 | 2.133 | 32.54 | 32.54 | 34.26 | 34.26 | 95 | 41.95 |
| Longitude | -119.4 | -119.6 | 7.088 | 1.999 | -124.3 | -124.3 | -118.5 | -118.5 | 190 | -114.3 |
| MedHouseVal | — | 2.068 | — | 1.154 | — | 0.15 | — | 1.797 | — | 5 |
