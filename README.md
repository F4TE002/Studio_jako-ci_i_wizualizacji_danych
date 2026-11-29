# Studio jakości i wizualizacji danych

Projekt 2 z przedmiotu **Programowanie V** — aplikacja prowadząca użytkownika od wczytania
pliku CSV przez diagnozę i czyszczenie danych do wizualizacji i eksportu wyników.
Każda operacja zmieniająca zbiór jest zapisywana w dzienniku (ślad zmian), więc wynik
da się uzasadnić i odtworzyć.

## Stan realizacji

| Etap | Zakres | Status |
|---|---|---|
| Lab. 6 | Pandas: profil danych, reguły jakości, pipeline czyszczenia, raport przed/po, `cleaned.csv` | ✅ gotowe |
| Lab. 7 | Matplotlib/Seaborn: histogram, punktowy, pudełkowy, słupkowy, korelacja; wykresy przed/po; eksport PNG/SVG/PDF | ✅ gotowe |
| Lab. 8 | GUI Tkinter/ttk: wczytywanie, podgląd, profil, operacje czyszczenia, wybór parametrów wykresu | ✅ gotowe |
| Lab. 9 | Osadzenie wykresu, eksport PNG/PDF/SVG, testy GUI, oddanie | ⏳ |

## Wymagania i instalacja

- Python ≥ 3.10 (testowane na 3.14, pandas 3.0)

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
```

## Uruchomienie

Zbiór referencyjny od prowadzącego: `data/raw/california_housing_projekt2.csv`
(zmodyfikowany California Housing w wariancie nazw kolumn scikit-learn).

### Lab. 6 — profil, czyszczenie, raport

```bash
python -m studio.cli data/raw/california_housing_projekt2.csv
```

Opcje: `--config` (reguły, domyślnie `config/cleaning_config.json`), `--out` (katalog,
domyślnie `output`), `--sep ";"` (wymuszony separator), `--encoding cp1250`,
`--skip-bad-lines` (pomija wadliwe wiersze zamiast przerywać).

Wyniki w katalogu `output/`:

- `cleaned.csv` — oczyszczone dane (UTF-8, przecinek),
- `report.md` — raport przed/po: profil, wykryte problemy, dziennik operacji, statystyki,
- `audit_log.csv` — ślad zmian w formie tabeli.

### Lab. 7 — wykresy przed/po i korelacja

```bash
python -m studio.charts_cli data/raw/california_housing_projekt2.csv
```

Skrypt wykonuje w pamięci ten sam pipeline czyszczenia co Lab. 6, a następnie rysuje zestaw
wykresów z `config/charts_config.json` (opcje: `--charts`, `--config`, `--out`). Wyniki
w `output/charts/`: wykresy PNG + SVG oraz `correlation_report.md`. Wnioski z analizy:
[`docs/lab7_wnioski.md`](docs/lab7_wnioski.md).

Pojedynczy wykres z kodu — ta sama funkcja posłuży GUI w Lab. 8:

```python
from studio.visualization import ChartSpec, build_chart, save_figure
fig = build_chart(dane, ChartSpec("bar", x="MedInc", y="MedHouseVal", agg="mean", x_bins=5))
save_figure(fig, "wykres.pdf")          # .png / .pdf / .svg
```

### Lab. 8 — aplikacja okienkowa

```bash
python -m studio.gui                                          # wybór pliku przyciskiem „Otwórz CSV…”
python -m studio.gui data/raw/california_housing_projekt2.csv # od razu wczytuje plik
```

- **Pasek narzędzi:** wybór pliku, separator i kodowanie (domyślnie wykrywane), opcja
  pomijania wadliwych wierszy, reset do danych surowych.
- **Dane:** podgląd pierwszych 200 rekordów — bieżących albo surowych.
- **Profil:** liczba rekordów i kolumn, braki (liczba i %), pełne duplikaty, błędne wpisy
  z listą tokenów, kolumny stałe; tabela typów/braków/unikalności i statystyki opisowe.
- **Czyszczenie:** pipeline z konfiguracji albo pojedyncze operacje z parametrami
  (duplikaty, konwersja typów, strategia braków, reguła zakresu z podglądem „Sprawdź (bez
  zmian)”, outliery IQR) oraz dziennik operacji na żywo.
- **Wykres:** rodzaj wykresu i kolumny — listy zawierają tylko kolumny poprawne dla danego
  wykresu i roli, nieużywane pola są wyłączone; „Sprawdź parametry” blokuje niepoprawny
  wybór z komunikatem. Osadzenie wykresu w oknie i eksport: Lab. 9.

Architektura: `studio/gui/controller.py` (`AppController`) trzyma stan i całą logikę bez
zależności od Tkinter; okno (`studio/gui/app.py`) i zakładki (`tabs.py`) tylko wywołują
kontroler i odświeżają się, gdy ten ogłosi zmianę zbioru. Każda akcja przechodzi przez
`MainWindow.run`, które zamienia przewidziane błędy na komunikat — błędny plik ani zły
parametr nie zamykają aplikacji. Scenariusze testów GUI: [`docs/testy_gui.md`](docs/testy_gui.md).

### Zbiór demonstracyjny

`python -m studio.sample_data` generuje syntetyczny zbiór (schemat Kaggle) z kontrolowaną,
zapisaną w manifeście liczbą problemów — używany w testach wykrywania.

## Struktura

```
studio/
  loading.py      wczytywanie CSV: separator , ; \t |, przecinek dziesiętny, UTF-8/CP1250, kontrolowane błędy
  profiling.py    profil: rozmiar, typy, statystyki, braki (liczba i %), duplikaty, unikalność, kolumny stałe
  quality.py      reguły zakresu i dozwolonych kategorii, IQR — wyłącznie WYKRYWANIE
  cleaning.py     czyste funkcje czyszczące (kopie danych, zwracają liczbę zmian)
  session.py      DataSession: raw / current / audit_log, reset, eksport
  pipeline.py     pipeline sterowany plikiem JSON + walidacja konfiguracji
  report.py       raport Markdown przed/po
  cli.py          skrypt Lab. 6
  sample_data.py  generator zbioru demonstracyjnego + manifest problemów
  visualization.py  4 typy wykresów + mapa korelacji; ChartSpec, walidacja typów, eksport (Lab. 7)
  correlation.py    macierz korelacji (Pearson/Spearman), siła zależności, neutralne opisy
  labels.py         czytelne nazwy kolumn i jednostki do tytułów i osi
  charts_cli.py     skrypt Lab. 7
  gui/
    controller.py   AppController: stan sesji, operacje, parsowanie pól, listy kolumn (bez Tkinter)
    widgets.py      tabela danych, listy wyboru, komunikaty
    tabs.py         zakładki: Dane, Profil, Czyszczenie, Wykres
    app.py          główne okno, obsługa błędów, `python -m studio.gui`
config/cleaning_config.json   reguły jakości i strategie
config/charts_config.json     zestaw wykresów Lab. 7
data/raw/                     zbiór referencyjny + zbiór demonstracyjny
data/test/                    małe pliki testowe (opis: data/test/README.md)
docs/lab7_wnioski.md          interpretacja wykresów i korelacji
docs/testy_gui.md             scenariusze testów GUI z oczekiwanymi wynikami
output/                       cleaned.csv, raport, dziennik; output/charts/ — wykresy
tests/                        testy pytest
```

## Reguły i uzasadnienie strategii

Pipeline wykonuje kroki w stałej kolejności:

1. **Pełne duplikaty** — usuwane jako pierwsze, zanim jakakolwiek zmiana mogłaby sprawić,
   że różne rekordy staną się identyczne. Domyślnie porównywane są wszystkie kolumny;
   klucz można wskazać jawnie (`duplicates.subset`).
2. **Konwersja typów** — kolumna tekstowa, w której ≥ 80% wartości to liczby, jest uznawana
   za liczbową z błędnymi tokenami (np. `?`, `brak`); tokeny zamieniane są na braki, a ich
   lista trafia do raportu.
3. **Normalizacja tekstu** — `" near bay"` → `"NEAR BAY"` (usunięcie spacji, wielkie litery).
4. **Reguły zakresu i kategorii** — granice fizycznie/definicyjnie możliwych wartości
   (np. szerokość geograficzna Kalifornii 32.5–42°, `housing_median_age` 1–52 — w źródle
   wartości są obcięte na 52, `median_house_value` ≤ 500 001 — obcięcie w spisie 1990).
   Moduł `quality` tylko **wykrywa** naruszenia; zmiana danych następuje wyłącznie
   według akcji jawnie wybranej w konfiguracji (`set_nan` / `drop` / `clip` / `flag`).
   Domyślnie `set_nan`: wartość niemożliwa to błąd pomiaru, więc traktujemy ją jak brak.
   Dla zbioru referencyjnego dodatkowo **`AveRooms` ≤ 50 i `AveOccup` ≤ 20**: to średnie na
   gospodarstwo domowe, a wyższe wartości (w danych nawet 553 pokoje i 4 849 osób) nie opisują
   żadnego gospodarstwa — to błędy lub artefakty obszarów z miejscami zbiorowymi. Dotyczy to
   ok. 0,3% rekordów; uzasadnienie i wpływ na korelacje: `docs/lab7_wnioski.md`, p. 4.
5. **Braki** — po krokach 2–4, bo one mogą tworzyć nowe braki.
   - kolumny liczbowe: **mediana** — odporna na skośność i outliery (typowe dla danych spisowych),
   - kolumny tekstowe: **dominanta** (wynik deterministyczny — przy remisie pierwsza alfabetycznie),
   - zmienna celu `median_house_value`: **usunięcie rekordu** — imputacja wartości, którą
     chcemy później analizować/przewidywać, fałszowałaby wnioski.
   - dostępne także: `mean`, `constant`, `drop` dla dowolnej kolumny.
6. **Outliery (IQR, k = 1.5)** — granice [Q1 − 1.5·IQR, Q3 + 1.5·IQR]. Domyślnie są tylko
   **oznaczane** kolumną `<kolumna>_outlier_iqr`, a nie usuwane: duże wartości liczby pokoi
   czy populacji odpowiadają po prostu dużym obszarom spisowym i są prawdziwe. Wartości
   błędne usuwa krok 4. Dla kolumny o IQR = 0 nie wykrywa się outlierów. Akcje
   `clip` (winsoryzacja) i `drop` są dostępne, ale wymagają świadomej decyzji w konfiguracji.

Konfiguracja zawiera reguły dla obu wariantów nazw kolumn California Housing
(Kaggle: `median_income`…, scikit-learn: `MedInc`…). Reguły dla nieobecnych kolumn są
pomijane i wypisywane w sekcji „Ostrzeżenia” raportu.

### Gwarancje

- `DataSession.raw` nigdy nie jest modyfikowane; `reset()` przywraca dane surowe bez
  ponownego wczytywania pliku.
- Po każdej operacji sesja automatycznie sprawdza, że **kolumny niezwiązane z operacją
  nie zmieniły się** (kolumna `unrelated_columns_unchanged` w dzienniku).
- Wynik jest **powtarzalny**: brak losowości w pipeline; raport podaje SHA-256 pliku `cleaned.csv`.

## Wykresy — zasady

- Cztery typy: **histogram** (kolumna liczbowa), **punktowy** (dwie różne kolumny liczbowe,
  opcjonalnie kolor wg ≤ 3 kategorii), **pudełkowy** (kolumna liczbowa, opcjonalnie w grupach),
  **słupkowy** (liczność lub średnia/mediana/suma w kategoriach). Liczbową kolumnę można
  podzielić na równoliczne przedziały kwantylowe (`x_bins`) — zbiór referencyjny nie ma
  kolumn tekstowych, więc grupy tworzymy np. z dochodu.
- **Walidacja typów przed rysowaniem.** Kolumna tekstowa, stała, pusta, ta sama na obu osiach,
  zbyt wiele kategorii albo nieznany format eksportu → `ChartError` z komunikatem, jak to
  naprawić. `valid_columns()` zwraca kolumny poprawne dla danej roli (pod listy w GUI).
- Każdy wykres ma tytuł, opisy osi z jednostkami i podtytuł z liczbą obserwacji;
  punktowy podaje też r Pearsona.
- Funkcje zwracają `matplotlib.figure.Figure` bez użycia `pyplot` (brak stanu globalnego) —
  gotowe do osadzenia przez `FigureCanvasTkAgg` i zapisu do PNG/PDF/SVG.
- `trim_quantile` przycina tylko **widok** do percentyli (np. 1–99) i zawsze podaje w podtytule,
  ile punktów ukryto; dane się nie zmieniają.
- Kolory: pomarańczowy = przed czyszczeniem, niebieski = po (stale we wszystkich wykresach);
  paleta sprawdzona pod kątem zaburzeń widzenia barw; mapa korelacji — skala rozbieżna
  niebieski–szary–czerwony od −1 do 1.
- Korelacja: Pearson i Spearman; raport i wnioski używają sformułowań o **współzmienności**
  i zawsze zawierają zastrzeżenie, że korelacja nie oznacza przyczynowości.

## Testy

```bash
python -m pytest -v
```

| Przypadek z macierzy testów | Test |
|---|---|
| CSV z przecinkiem i średnikiem | `test_loading.py::test_comma_and_semicolon_give_same_frame` |
| Braki liczbowe i tekstowe | `test_cleaning.py::test_numeric_imputation`, `test_text_missing_mode_and_constant` |
| Duplikaty (kontrolowana para) | `test_cleaning.py::test_only_full_duplicates_are_removed`, `test_duplicates_by_explicit_key` |
| Wartość poza zakresem — wykrycie bez zmiany | `test_quality.py::test_range_rule_detects_without_modifying` |
| Błędny plik / kodowanie / pusty plik | `test_loading.py` |
| Niepoprawne parametry reguły i konfiguracji | `test_quality.py::test_invalid_rule_parameters_raise`, `test_session_pipeline.py::test_invalid_config_is_rejected` |
| Raport wykrywa przygotowane problemy | `test_session_pipeline.py::test_profile_detects_all_injected_problems` |
| Powtarzalność i ponowny odczyt eksportu | `test_session_pipeline.py::test_cli_writes_reloadable_outputs` |
| Stała lub nienumeryczna kolumna — wykres zablokowany z komunikatem | `test_visualization.py::test_invalid_charts_are_blocked_with_message` |
| Cztery typy wykresów mają tytuł i opisy osi | `test_visualization.py::test_valid_specs_produce_titled_figure` |
| Eksport PNG/PDF/SVG da się otworzyć | `test_visualization.py::test_export_formats_can_be_reopened` |
| Korelacja: wartości, odporność Spearmana, brak sformułowań przyczynowych | `test_correlation.py` |
| GUI: błędny plik nie zamyka aplikacji, kontrolki odświeżają się po zmianie zbioru | `test_gui_window.py`, `test_gui_controller.py` (scenariusze: `docs/testy_gui.md`) |
| GUI: niepoprawny wykres zablokowany z komunikatem | `test_gui_window.py::test_invalid_chart_is_blocked_with_message` |

Raport z ostatniego uruchomienia: **143 testy, 143 zaliczone** (Python 3.14.3, pandas 3.0.3,
matplotlib 3.10.9, seaborn 0.13.2, Tk 8.6.15). Testy okna tworzą ukryte okno Tk i są pomijane
w środowisku bez ekranu.

## Znane ograniczenia

- Wykrywanie separatora analizuje pierwsze 50 wierszy; nietypowe pliki można wczytać z `--sep`.
- Przecinek dziesiętny jest rozpoznawany tylko w plikach, w których separatorem pól nie jest przecinek.
- Zbiór `data/raw/california_housing_sample.csv` jest **syntetyczny** (schemat jak California
  Housing z Kaggle) — służy do testów wykrywania problemów, nie do analizy.
- Progi `AveRooms` ≤ 50 i `AveOccup` ≤ 20 obejmują też kilkanaście prawdziwych (choć
  nieinterpretowalnych) wartości z oryginalnego zbioru, nie tylko wartości dodane sztucznie.
- Wykresy punktowe z ponad 2000 punktów są w PDF/SVG rastrowane (mniejszy plik).

## Źródła i biblioteki

- pandas — https://pandas.pydata.org/docs/ (read_csv, braki danych, duplikaty)
- Reguła IQR (Tukey, 1977) — granice Q1 − 1.5·IQR, Q3 + 1.5·IQR
- Opis zbioru California Housing — Pace & Barry (1997); dokumentacja scikit-learn `fetch_california_housing`
- Kod inspiracyjny z instrukcji projektu (`DataSession`, `iqr_mask`, `histogram_figure`)
- Matplotlib — https://matplotlib.org/stable/ (Figure bez pyplot, osadzanie w Tk)
- Seaborn — https://seaborn.pydata.org/tutorial.html (boxplot, heatmap)
- Biblioteki: pandas, numpy, matplotlib, seaborn, pytest

## Wykorzystanie narzędzi AI

Projekt był realizowany z pomocą asystenta AI **Claude (Anthropic)** w narzędziu Claude Code.
AI pomagało w:

- zaprojektowaniu struktury pakietu i modelu sesji (na bazie kodu inspiracyjnego z instrukcji),
- pisaniu kodu wczytywania, profilowania, reguł jakości, czyszczenia i raportu,
- pisaniu kodu wykresów i analizy korelacji oraz przygotowaniu wniosków z wykresów (Lab. 7),
- zaprojektowaniu i napisaniu interfejsu Tkinter (kontroler, zakładki) oraz testów GUI (Lab. 8),
- przygotowaniu testów automatycznych, danych testowych i generatora zbioru demonstracyjnego,
- redagowaniu dokumentacji.

Autor przejrzał wygenerowany kod, uruchomił testy, rozumie zastosowane rozwiązania
i odpowiada za decyzje dotyczące strategii czyszczenia danych.

## Autorzy

- Grzegorz Dyląg, 105573
