# Analiza korelacji — przed i po czyszczeniu

> **Uwaga:** Korelacja opisuje jedynie współzmienność dwóch zmiennych. Nie dowodzi, że jedna zmienna wpływa na drugą: obie mogą zależeć od trzeciego czynnika (np. położenia geograficznego), zależność może być odwrotna albo wynikać z budowy samych zmiennych.

## Korelacja Pearsona — 10 najsilniejszych par (po czyszczeniu)
| var_1 | var_2 | r_przed | r_po | zmiana | siła_po |
|---|---|---|---|---|---|
| Latitude | Longitude | -0.23 | -0.92 | -0.69 | bardzo silna |
| MedInc | MedHouseVal | 0.56 | 0.68 | 0.12 | silna |
| AveRooms | AveBedrms | 0.15 | 0.49 | 0.34 | umiarkowana |
| MedInc | AveRooms | 0.05 | 0.43 | 0.38 | umiarkowana |
| HouseAge | Population | -0.3 | -0.29 | 0 | słaba |
| AveOccup | MedHouseVal | 0 | -0.24 | -0.24 | słaba |
| HouseAge | AveRooms | -0.02 | -0.2 | -0.18 | bardzo słaba |
| AveRooms | MedHouseVal | 0.03 | 0.19 | 0.16 | bardzo słaba |
| Population | AveOccup | 0.01 | 0.17 | 0.16 | bardzo słaba |
| AveOccup | Longitude | 0 | 0.15 | 0.15 | bardzo słaba |

## Korelacja Spearmana — 10 najsilniejszych par (po czyszczeniu)
| var_1 | var_2 | r_przed | r_po | zmiana | siła_po |
|---|---|---|---|---|---|
| Latitude | Longitude | -0.88 | -0.88 | 0 | bardzo silna |
| MedInc | MedHouseVal | 0.67 | 0.67 | -0 | silna |
| MedInc | AveRooms | 0.64 | 0.64 | -0 | silna |
| HouseAge | Population | -0.29 | -0.28 | 0 | słaba |
| AveRooms | MedHouseVal | 0.26 | 0.26 | 0 | słaba |
| AveOccup | MedHouseVal | -0.25 | -0.25 | -0 | słaba |
| MedInc | AveBedrms | -0.25 | -0.25 | 0 | słaba |
| Population | AveOccup | 0.24 | 0.24 | -0 | słaba |
| HouseAge | AveRooms | -0.23 | -0.23 | 0 | słaba |
| AveOccup | Longitude | 0.18 | 0.18 | -0 | bardzo słaba |

## Opisy najważniejszych par (Pearson, dane oczyszczone)

- Bardzo silna ujemna korelacja (r = -0.92) między „Szerokość geograficzna” a „Długość geograficzna”: wyższym wartościom pierwszej zmiennej towarzyszą zwykle niższe wartości drugiej. To współzmienność, nie dowód wpływu.
- Silna dodatnia korelacja (r = 0.68) między „Mediana dochodu” a „Wartość domu”: wyższym wartościom pierwszej zmiennej towarzyszą zwykle wyższe wartości drugiej. To współzmienność, nie dowód wpływu.
- Umiarkowana dodatnia korelacja (r = 0.49) między „Liczba pokoi” a „Liczba sypialni”: wyższym wartościom pierwszej zmiennej towarzyszą zwykle wyższe wartości drugiej. To współzmienność, nie dowód wpływu.
- Umiarkowana dodatnia korelacja (r = 0.43) między „Mediana dochodu” a „Liczba pokoi”: wyższym wartościom pierwszej zmiennej towarzyszą zwykle wyższe wartości drugiej. To współzmienność, nie dowód wpływu.
- Słaba ujemna korelacja (r = -0.29) między „Wiek budynków” a „Populacja”: wyższym wartościom pierwszej zmiennej towarzyszą zwykle niższe wartości drugiej. To współzmienność, nie dowód wpływu.
- Słaba ujemna korelacja (r = -0.24) między „Osoby w gospodarstwie” a „Wartość domu”: wyższym wartościom pierwszej zmiennej towarzyszą zwykle niższe wartości drugiej. To współzmienność, nie dowód wpływu.

## Jak czytać
- Skala siły |r|: < 0,2 bardzo słaba, 0,2–0,4 słaba, 0,4–0,6 umiarkowana, 0,6–0,8 silna, ≥ 0,8 bardzo silna.
- Pearson mierzy zależność **liniową** i jest wrażliwy na wartości skrajne; Spearman (rangowy) mierzy zależność monotoniczną i jest na nie odporny.
- Duża różnica r przed/po oznacza, że wynik był zniekształcony błędnymi danymi.
