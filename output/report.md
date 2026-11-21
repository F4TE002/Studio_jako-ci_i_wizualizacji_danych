# Raport jakości danych — przed i po czyszczeniu

## 1. Źródło i parametry
- Plik wejściowy: `data/raw/california_housing_projekt2.csv` (SHA-256: `c8e069bad7d4b938…`)
- Separator: przecinek, kodowanie: `utf-8-sig`, separator dziesiętny: `.`, pominięte wadliwe wiersze: 0
- Konfiguracja reguł: `config/cleaning_config.json`
- Plik wynikowy: `output/cleaned.csv` (SHA-256: `8798fb92d582e296…`) — identyczny skrót przy każdym uruchomieniu potwierdza powtarzalność.

## 2. Podsumowanie
| miara | przed | po |
|---|---|---|
| Liczba rekordów | 20840 | 20504 |
| Liczba kolumn | 9 | 15 |
| Braki (komórki) | 1080 | 0 |
| Pełne duplikaty | 200 | 0 |
| Błędne tokeny w kolumnach liczbowych | 24 | 0 |
| Naruszenia reguł jakości | 169 | 0 |

## 3. Wykryte problemy (dane surowe)
### 3.1 Profil kolumn
| column | dtype | missing | missing_pct | unique | constant |
|---|---|---|---|---|---|
| MedInc | str | 120 | 0.58 | 12884 | nie |
| HouseAge | str | 120 | 0.58 | 59 | nie |
| AveRooms | float64 | 120 | 0.58 | 19279 | nie |
| AveBedrms | float64 | 120 | 0.58 | 14162 | nie |
| Population | str | 120 | 0.58 | 3890 | nie |
| AveOccup | float64 | 120 | 0.58 | 18738 | nie |
| Latitude | float64 | 120 | 0.58 | 863 | nie |
| Longitude | float64 | 120 | 0.58 | 845 | nie |
| MedHouseVal | str | 120 | 0.58 | 3844 | nie |

### 3.2 Nieliczbowe tokeny w kolumnach liczbowych
| column | token | count |
|---|---|---|
| MedInc | -- | 1 |
| MedInc | do sprawdzenia | 1 |
| MedInc | ? | 1 |
| MedInc | error | 1 |
| MedInc | nieznane | 1 |
| MedInc | brak | 1 |
| HouseAge | brak | 1 |
| HouseAge | error | 1 |
| HouseAge | -- | 1 |
| HouseAge | do sprawdzenia | 1 |
| HouseAge | nieznane | 1 |
| HouseAge | ? | 1 |
| Population | do sprawdzenia | 1 |
| Population | ? | 1 |
| Population | error | 1 |
| Population | brak | 1 |
| Population | nieznane | 1 |
| Population | -- | 1 |
| MedHouseVal | ? | 1 |
| MedHouseVal | do sprawdzenia | 1 |
| MedHouseVal | nieznane | 1 |
| MedHouseVal | -- | 1 |
| MedHouseVal | brak | 1 |
| MedHouseVal | error | 1 |

### 3.3 Reguły jakości (tylko wykrycie — bez zmiany danych)
| rule | column | violations | violations_pct | examples |
|---|---|---|---|---|
| Longitude ∈ [-124.5, -114] | Longitude | 10 | 0.05 | 190.0 |
| Latitude ∈ [32.5, 42] | Latitude | 10 | 0.05 | 95.0 |
| HouseAge ∈ [1, 52] | HouseAge | 10 | 0.05 | -5.0 |
| MedInc ∈ [0.4999, 15.0001] | MedInc | 30 | 0.14 | 36.00024, -3.0, 34.50023, 39.00026, 43.50029 |
| AveRooms ∈ [0.5, 50] | AveRooms | 39 | 0.19 | 383.154545, 59.875, 56.26923076923077, 354.772727, 132.53333333333333 |
| AveBedrms ∈ [0.1, +∞] | AveBedrms | 10 | 0.05 | -1.0 |
| Population ∈ [1, +∞] | Population | 10 | 0.05 | -100.0 |
| AveOccup ∈ [0.5, 20] | AveOccup | 40 | 0.19 | 4476.0, 2859.666667, -4.0, 4849.0, 33.95294117647059 |
| MedHouseVal ∈ [0.14999, 5.00001] | MedHouseVal | 10 | 0.05 | -2.0 |

### 3.4 Pełne duplikaty: **200**

## 4. Dziennik operacji (ślad zmian)
Kolumna `unrelated_columns_unchanged` potwierdza, że operacja nie zmieniła kolumn spoza swojego zakresu (sprawdzane automatycznie po każdym kroku).

| step | operation | columns | params | rows_before | rows_after | rows_affected | cells_changed | unrelated_columns_unchanged |
|---|---|---|---|---|---|---|---|---|
| 1 | usunięcie duplikatów |  | subset=wszystkie kolumny; keep=first; removed_rows=200 | 20840 | 20640 | 200 | 0 | tak |
| 2 | konwersja na liczby | MedInc | invalid_tokens={'--': 1, 'do sprawdzenia': 1, '?': 1, 'error': 1, 'nieznane': 1, 'brak': 1} | 20640 | 20640 | 6 | 6 | tak |
| 3 | konwersja na liczby | HouseAge | invalid_tokens={'brak': 1, 'error': 1, '--': 1, 'do sprawdzenia': 1, 'nieznane': 1, '?': 1} | 20640 | 20640 | 6 | 6 | tak |
| 4 | konwersja na liczby | Population | invalid_tokens={'do sprawdzenia': 1, '?': 1, 'error': 1, 'brak': 1, 'nieznane': 1, '--': 1} | 20640 | 20640 | 6 | 6 | tak |
| 5 | konwersja na liczby | MedHouseVal | invalid_tokens={'?': 1, 'do sprawdzenia': 1, 'nieznane': 1, '--': 1, 'brak': 1, 'error': 1} | 20640 | 20640 | 6 | 6 | tak |
| 6 | reguła zakresu | Longitude | rule=Longitude ∈ [-124.5, -114]; action=set_nan | 20640 | 20640 | 10 | 10 | tak |
| 7 | reguła zakresu | Latitude | rule=Latitude ∈ [32.5, 42]; action=set_nan | 20640 | 20640 | 10 | 10 | tak |
| 8 | reguła zakresu | HouseAge | rule=HouseAge ∈ [1, 52]; action=set_nan | 20640 | 20640 | 10 | 10 | tak |
| 9 | reguła zakresu | MedInc | rule=MedInc ∈ [0.4999, 15.0001]; action=set_nan | 20640 | 20640 | 30 | 30 | tak |
| 10 | reguła zakresu | AveRooms | rule=AveRooms ∈ [0.5, 50]; action=set_nan | 20640 | 20640 | 39 | 39 | tak |
| 11 | reguła zakresu | AveBedrms | rule=AveBedrms ∈ [0.1, +∞]; action=set_nan | 20640 | 20640 | 10 | 10 | tak |
| 12 | reguła zakresu | Population | rule=Population ∈ [1, +∞]; action=set_nan | 20640 | 20640 | 10 | 10 | tak |
| 13 | reguła zakresu | AveOccup | rule=AveOccup ∈ [0.5, 20]; action=set_nan | 20640 | 20640 | 40 | 40 | tak |
| 14 | reguła zakresu | MedHouseVal | rule=MedHouseVal ∈ [0.14999, 5.00001]; action=set_nan | 20640 | 20640 | 10 | 10 | tak |
| 15 | obsługa braków | MedHouseVal | strategy=drop; removed_rows=136 | 20640 | 20504 | 136 | 0 | tak |
| 16 | obsługa braków | MedInc | strategy=median; fill_value=3.536 | 20504 | 20504 | 156 | 156 | tak |
| 17 | obsługa braków | HouseAge | strategy=median; fill_value=29.0 | 20504 | 20504 | 136 | 136 | tak |
| 18 | obsługa braków | AveRooms | strategy=median; fill_value=5.2288557213930345 | 20504 | 20504 | 159 | 159 | tak |
| 19 | obsługa braków | AveBedrms | strategy=median; fill_value=1.0487302838309502 | 20504 | 20504 | 130 | 130 | tak |
| 20 | obsługa braków | Population | strategy=median; fill_value=1166.0 | 20504 | 20504 | 136 | 136 | tak |
| 21 | obsługa braków | AveOccup | strategy=median; fill_value=2.8180159733394623 | 20504 | 20504 | 160 | 160 | tak |
| 22 | obsługa braków | Latitude | strategy=median; fill_value=34.26 | 20504 | 20504 | 130 | 130 | tak |
| 23 | obsługa braków | Longitude | strategy=median; fill_value=-118.49 | 20504 | 20504 | 130 | 130 | tak |
| 24 | outliery (IQR) | MedInc, MedInc_outlier_iqr | method=IQR; factor=1.5; action=flag; lower=-0.678262; upper=7.980237 | 20504 | 20504 | 687 | 0 | tak |
| 25 | outliery (IQR) | AveRooms, AveRooms_outlier_iqr | method=IQR; factor=1.5; action=flag; lower=2.049386; upper=8.437337 | 20504 | 20504 | 514 | 0 | tak |
| 26 | outliery (IQR) | AveBedrms, AveBedrms_outlier_iqr | method=IQR; factor=1.5; action=flag; lower=0.867629; upper=1.237727 | 20504 | 20504 | 1425 | 0 | tak |
| 27 | outliery (IQR) | Population, Population_outlier_iqr | method=IQR; factor=1.5; action=flag; lower=-606.5; upper=3117.5 | 20504 | 20504 | 1206 | 0 | tak |
| 28 | outliery (IQR) | AveOccup, AveOccup_outlier_iqr | method=IQR; factor=1.5; action=flag; lower=1.172399; upper=4.538341 | 20504 | 20504 | 724 | 0 | tak |
| 29 | outliery (IQR) | MedHouseVal, MedHouseVal_outlier_iqr | method=IQR; factor=1.5; action=flag; lower=-0.9805; upper=4.8235 | 20504 | 20504 | 1064 | 0 | tak |

## 5. Stan po czyszczeniu
### 5.1 Profil kolumn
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

### 5.2 Reguły jakości po czyszczeniu
| rule | column | violations | violations_pct | examples |
|---|---|---|---|---|
| Longitude ∈ [-124.5, -114] | Longitude | 0 | 0 |  |
| Latitude ∈ [32.5, 42] | Latitude | 0 | 0 |  |
| HouseAge ∈ [1, 52] | HouseAge | 0 | 0 |  |
| MedInc ∈ [0.4999, 15.0001] | MedInc | 0 | 0 |  |
| AveRooms ∈ [0.5, 50] | AveRooms | 0 | 0 |  |
| AveBedrms ∈ [0.1, +∞] | AveBedrms | 0 | 0 |  |
| Population ∈ [1, +∞] | Population | 0 | 0 |  |
| AveOccup ∈ [0.5, 20] | AveOccup | 0 | 0 |  |
| MedHouseVal ∈ [0.14999, 5.00001] | MedHouseVal | 0 | 0 |  |

### 5.3 Obserwacje odstające (IQR, k = 1.5)
Outliery są **oznaczane** kolumnami `*_outlier_iqr`, a nie usuwane: w danych spisowych duże wartości (np. liczba pokoi w dużym obszarze) są zwykle prawdziwe. Błędy (wartości niemożliwe) obsługują reguły zakresu w kroku 4.

| column | granica dolna (po) | granica górna (po) | outliery przed | outliery po | % po |
|---|---|---|---|---|---|
| MedInc | -0.6783 | 7.98 | 706 | 687 | 3.35 |
| AveRooms | 2.049 | 8.437 | 542 | 514 | 2.51 |
| AveBedrms | 0.8676 | 1.238 | 1439 | 1425 | 6.95 |
| Population | -606.5 | 3 117.5 | 1205 | 1206 | 5.88 |
| AveOccup | 1.172 | 4.538 | 747 | 724 | 3.53 |
| MedHouseVal | -0.9805 | 4.823 | 1086 | 1064 | 5.19 |

## 6. Statystyki opisowe kolumn liczbowych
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

## 7. Ostrzeżenia
- normalizacja tekstu: pominięto — kolumny nieobecne w danych: ocean_proximity
- reguły jakości: pominięto — kolumny nieobecne w danych: longitude, latitude, housing_median_age, total_rooms, total_bedrooms, population, households, median_income, median_house_value, ocean_proximity
- strategia braków: pominięto — kolumny nieobecne w danych: median_house_value
- outliery: pominięto — kolumny nieobecne w danych: total_rooms, total_bedrooms, population, households, median_income, median_house_value
