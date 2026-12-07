# Studio jakości i wizualizacji danych

Projekt 2 z przedmiotu **Programowanie V**: aplikacja okienkowa, która prowadzi użytkownika
od wczytania pliku CSV przez diagnozę i czyszczenie danych do wizualizacji i eksportu
wyników. Każda operacja zmieniająca zbiór trafia do dziennika (ślad zmian), więc wynik
da się uzasadnić i odtworzyć.

## Wymagania i instalacja

- Python ≥ 3.10 (testowane na 3.14, pandas 3.0), Tkinter (w standardowej instalacji Pythona)

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/macOS: source .venv/bin/activate)
pip install -r requirements.txt
```

## Uruchomienie

```bash
python -m studio.gui                                          # okno; plik wybierany przyciskiem „Otwórz CSV…”
python -m studio.gui data/raw/california_housing_projekt2.csv # okno z od razu wczytanym plikiem
python -m pytest                                              # testy
```

Zbiór referencyjny od prowadzącej: `data/raw/california_housing_projekt2.csv`
(zmodyfikowany California Housing w wariancie nazw kolumn scikit-learn). Aplikacja
przyjmuje też dowolny inny poprawny plik CSV.

## Funkcje aplikacji

Przepływ pracy: **Otwórz CSV → Profil → Czyszczenie → Wykres → Zapisz CSV / raport / wykres.**

- **Pasek narzędzi:** wybór pliku, separator i kodowanie (domyślnie wykrywane), opcja
  pomijania wadliwych wierszy, „Zapisz CSV…”, „Zapisz raport…”, „Reset do danych surowych”.
  Pasek stanu pokazuje plik, rozmiar danych bieżących i surowych oraz liczbę operacji.
- **Dane:** podgląd pierwszych 200 rekordów, bieżących albo surowych.
- **Profil:** liczba rekordów i kolumn, braki (liczba i %), pełne duplikaty, błędne wpisy
  z listą tokenów, kolumny stałe; tabela typów/braków/unikalności i statystyki opisowe.
- **Czyszczenie:** cały pipeline z konfiguracji albo pojedyncze operacje z parametrami
  (duplikaty, konwersja typów, strategia braków, reguła zakresu z podglądem „Sprawdź (bez
  zmian)”, outliery IQR) oraz dziennik operacji na żywo.
- **Wykres:** rodzaj wykresu i kolumny. Listy zawierają tylko kolumny poprawne dla danego
  wykresu i roli, nieużywane pola są wyłączone, niepoprawny wybór jest blokowany
  z komunikatem. Kolumny liczbowe zapisane jako tekst przez błędne wpisy są ukryte do czasu
  konwersji, a pod formularzem jest podpowiedź, które to kolumny i jak je udostępnić. „Rysuj wykres” osadza wykres w oknie (`FigureCanvasTkAgg`) z paskiem
  przybliżania i przesuwania. Poprzedni wykres jest przy tym usuwany, a po operacji
  czyszczenia wykres rysuje się ponownie z tymi samymi parametrami.
- **Eksport:**
  - „Zapisz CSV…” zapisuje bieżące dane i od razu **wczytuje plik ponownie**, sprawdzając
    liczbę rekordów i kolumn; wynik kontroli pojawia się w pasku stanu,
  - „Zapisz raport…”: `.md` to raport zmian (przed/po, dziennik z parametrami i liczbą
    rekordów przed/po, profil, statystyki), `.csv` to sam dziennik operacji,
  - „Zapisz wykres…” zapisuje PNG, PDF albo SVG w stałym rozmiarze, niezależnie od okna.
- **Błędy:** błędny lub pusty plik, złe kodowanie, zły typ kolumny, brak wyboru,
  niepoprawne parametry reguły i błąd zapisu kończą się komunikatem z podpowiedzią.
  Aplikacja działa dalej, a wcześniej wczytane dane zostają.

Architektura: `studio/gui/controller.py` (`AppController`) trzyma stan i całą logikę bez
zależności od Tkinter; okno (`studio/gui/app.py`) i zakładki (`tabs.py`) tylko wywołują
kontroler i odświeżają się, gdy ten ogłosi zmianę zbioru. Każda akcja przechodzi przez
`MainWindow.run`, które zamienia przewidziane błędy na komunikat. Logika danych (pakiet
`studio/`) nie zależy od GUI, więc te same funkcje obsługują okno, skrypty i testy.
Scenariusze testów GUI i eksportu: [`docs/testy_gui.md`](docs/testy_gui.md).

Przykładowe wyniki zapisane z aplikacji: `output/gui/` (raport zmian, dziennik, wykres
słupkowy i punktowy w PNG i PDF).

### Skrypty wsadowe (bez okna)

Te same operacje można wykonać z linii poleceń, np. żeby odtworzyć pliki wynikowe:

```bash
python -m studio.cli data/raw/california_housing_projekt2.csv         # cleaned.csv + raport
python -m studio.charts_cli data/raw/california_housing_projekt2.csv  # zestaw wykresów + korelacja
```

- `studio.cli` zapisuje w `output/`: `cleaned.csv` (UTF-8, przecinek), `report.md` (raport
  przed/po: profil, wykryte problemy, dziennik, statystyki) i `audit_log.csv`. Opcje:
  `--config`, `--out`, `--sep ";"`, `--encoding cp1250`, `--skip-bad-lines`.
- `studio.charts_cli` wykonuje w pamięci ten sam pipeline i rysuje wykresy przed/po
  z `config/charts_config.json` do `output/charts/` (PNG + SVG oraz `correlation_report.md`).
  Wnioski z analizy: [`docs/wnioski_z_analizy.md`](docs/wnioski_z_analizy.md).

Plik `output/cleaned.csv` zapisany z aplikacji i ze skryptu jest bajt w bajt identyczny.

`python -m studio.sample_data` generuje syntetyczny zbiór demonstracyjny (schemat Kaggle)
z kontrolowaną, zapisaną w manifeście liczbą problemów; używają go testy wykrywania.

## Struktura

```
studio/
  loading.py      wczytywanie CSV: separator , ; \t |, przecinek dziesiętny, UTF-8/CP1250, kontrolowane błędy
  profiling.py    profil: rozmiar, typy, statystyki, braki (liczba i %), duplikaty, unikalność, kolumny stałe
  quality.py      reguły zakresu i dozwolonych kategorii, IQR — wyłącznie WYKRYWANIE
  cleaning.py     czyste funkcje czyszczące (kopie danych, zwracają liczbę zmian)
  session.py      DataSession: raw / current / audit_log, reset, eksport
  pipeline.py     pipeline sterowany plikiem JSON + walidacja konfiguracji
  report.py       raporty Markdown: przed/po oraz raport zmian z aplikacji
  visualization.py  4 typy wykresów + mapa korelacji; ChartSpec, walidacja typów, eksport
  correlation.py    macierz korelacji (Pearson/Spearman), siła zależności, neutralne opisy
  labels.py         czytelne nazwy kolumn i jednostki do tytułów i osi
  cli.py            skrypt wsadowy: cleaned.csv + raport
  charts_cli.py     skrypt wsadowy: zestaw wykresów + raport korelacji
  sample_data.py    generator zbioru demonstracyjnego + manifest problemów
  gui/
    controller.py   AppController: stan sesji, operacje, parsowanie pól, listy kolumn, eksport (bez Tkinter)
    widgets.py      tabela danych, listy wyboru, komunikaty
    tabs.py         zakładki: Dane, Profil, Czyszczenie, Wykres (osadzony wykres + zapis)
    app.py          główne okno, obsługa błędów, zapis CSV/raportu, `python -m studio.gui`
config/cleaning_config.json   reguły jakości i strategie
config/charts_config.json     zestaw wykresów dla skryptu charts_cli
data/raw/                     zbiór referencyjny + zbiór demonstracyjny
data/test/                    małe pliki testowe (opis: data/test/README.md)
docs/wnioski_z_analizy.md     interpretacja wykresów i korelacji
docs/testy_gui.md             scenariusze testów GUI i eksportu z oczekiwanymi wynikami
output/                       cleaned.csv, report.md, audit_log.csv
output/charts/                wykresy przed/po i raport korelacji
output/gui/                   przykładowe eksporty z aplikacji (raport zmian, wykresy PNG/PDF)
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
   ok. 0,3% rekordów; uzasadnienie i wpływ na korelacje: `docs/wnioski_z_analizy.md`, p. 4.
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
| GUI: wykres osadzony w oknie, poprzedni canvas usuwany | `test_gui_window.py::test_chart_is_embedded_and_previous_canvas_removed`, `test_chart_follows_data_changes` |
| Eksport CSV z aplikacji da się ponownie wczytać | `test_export.py::test_exported_csv_reloads_with_same_content` |
| Eksport wykresu: PNG/PDF/SVG da się otworzyć | `test_export.py::test_exported_chart_can_be_opened` |
| Raport zmian i dziennik operacji | `test_export.py::test_report_md_and_audit_csv` |
| Błąd zapisu i zła nazwa pliku → komunikat | `test_export.py::test_write_error_gives_message_with_hint`, `test_wrong_export_name_is_rejected`, `test_gui_window.py::test_save_from_window_and_write_error` |

Raport z ostatniego uruchomienia: **158 testów, 158 zaliczonych** (Python 3.14.3, pandas 3.0.3,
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
- Zapis wykresu z aplikacji tworzy wykres od nowa w stałym rozmiarze, więc przybliżenie
  ustawione paskiem narzędzi nie trafia do pliku. Ikona dyskietki na pasku matplotlib
  zapisuje dokładnie bieżący widok, ale bez walidacji formatu.
- Podgląd danych w zakładce „Dane” pokazuje pierwsze 200 rekordów (cały zbiór jest w pamięci
  i w eksporcie).
- Dziennik operacji jest przechowywany w pamięci sesji. Żeby go zachować, trzeba go zapisać
  przyciskiem „Zapisz raport…”.

## Źródła i biblioteki

- pandas — https://pandas.pydata.org/docs/ (read_csv, braki danych, duplikaty)
- Reguła IQR (Tukey, 1977) — granice Q1 − 1.5·IQR, Q3 + 1.5·IQR
- Opis zbioru California Housing — Pace & Barry (1997); dokumentacja scikit-learn `fetch_california_housing`
- Kod inspiracyjny z instrukcji projektu (`DataSession`, `iqr_mask`, `histogram_figure`)
- Matplotlib — https://matplotlib.org/stable/ (Figure bez pyplot)
- Matplotlib: Embed in Tk — https://matplotlib.org/stable/gallery/user_interfaces/embedding_in_tk_sgskip.html
  (`FigureCanvasTkAgg`, `NavigationToolbar2Tk`)
- Tkinter / ttk — https://docs.python.org/3/library/tkinter.html (`filedialog`, `messagebox`, `Treeview`)
- Seaborn — https://seaborn.pydata.org/tutorial.html (boxplot, heatmap)
- Biblioteki: pandas, numpy, matplotlib, seaborn, tkinter (biblioteka standardowa), pytest

## Wykorzystanie narzędzi AI

Projekt był realizowany z pomocą asystenta AI **Claude (Anthropic)** w narzędziu Claude Code.
AI pomagało w:

- zaprojektowaniu struktury pakietu i modelu sesji (na bazie kodu inspiracyjnego z instrukcji),
- pisaniu kodu wczytywania, profilowania, reguł jakości, czyszczenia i raportu,
- pisaniu kodu wykresów i analizy korelacji oraz przygotowaniu wniosków z wykresów,
- zaprojektowaniu i napisaniu interfejsu Tkinter (kontroler, zakładki, osadzony wykres, eksport),
- przygotowaniu testów GUI i testów eksportu,
- przygotowaniu testów automatycznych, danych testowych i generatora zbioru demonstracyjnego,
- redagowaniu dokumentacji.

Autor przejrzał wygenerowany kod, uruchomił testy, rozumie zastosowane rozwiązania
i odpowiada za decyzje dotyczące strategii czyszczenia danych.

## Historia pracy

Historia zmian jest w repozytorium Git (`git log --oneline`). Każdy kamień milowy jest
podzielony na kilka commitów: logika, interfejs, testy, dokumentacja.

## Autorzy

- Grzegorz Dyląg, 105573
