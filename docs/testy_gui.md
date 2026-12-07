# Testy GUI i eksportu

Uruchomienie aplikacji: `python -m studio.gui` (opcjonalnie z plikiem: `python -m studio.gui data/raw/california_housing_projekt2.csv`).

Każdy scenariusz ma odpowiednik automatyczny: logika w `tests/test_gui_controller.py`
i `tests/test_export.py` (bez okna), a zachowanie okna w `tests/test_gui_window.py`
(prawdziwe okno Tk, ukryte; komunikaty przechwytywane zamiast okienek `messagebox`). Kolumna „Ręcznie” potwierdza
wykonanie scenariusza w uruchomionej aplikacji: wszystkie scenariusze sprawdzone ręcznie
(2026-12-07, Windows 11, zbiór referencyjny i pliki z `data/test/`), wynik zgodny z oczekiwanym.

| # | Scenariusz | Oczekiwany rezultat | Test automatyczny | Ręcznie |
|---|---|---|---|---|
| 1 | Otwórz `data/test/bad_line.csv` | Okno „Nie można wczytać pliku” z numerem wadliwego wiersza i podpowiedzią; aplikacja działa dalej | `test_bad_file_shows_message_and_window_survives` | ☑ |
| 2 | Zaznacz „Pomijaj wadliwe wiersze” i otwórz ten sam plik | Plik się wczytuje; komunikat o 1 pominiętym wierszu | `test_load_options_are_used` | ☑ |
| 3 | Otwórz `data/test/broken_encoding.csv`, `empty.csv`, `header_only.csv` | Komunikat z przyczyną (kodowanie / pusty plik / sam nagłówek); poprzednio wczytane dane zostają | `test_bad_file_keeps_previous_session` | ☑ |
| 4 | Otwórz zbiór referencyjny | Zakładka „Profil”: 20 840 rekordów, 9 kolumn, 1 080 braków (0,58%), 200 duplikatów, 24 błędne wpisy z listą tokenów | `test_load_notifies_and_exposes_profile` | ☑ |
| 5 | Otwórz `comma.csv`, potem `cp1250.csv` | Listy kolumn we wszystkich zakładkach, profil i pasek stanu pokazują nowy plik; wybór nieistniejącej już kolumny jest zastępowany pierwszą dostępną | `test_controls_refresh_after_dataset_change`, `test_column_lists_refresh_after_dataset_change` | ☑ |
| 6 | Czyszczenie → „Usuń pełne duplikaty” | Wpis w dzienniku (200 rekordów), licznik duplikatów = 0 | `test_operation_updates_log_and_reset` | ☑ |
| 7 | Reguła zakresu `AveOccup`, max 20 → „Sprawdź (bez zmian)” | Komunikat „Reguła wykrywa N rekordów… dane NIE zostały zmienione”; dziennik bez nowego wpisu | `test_range_check_does_not_modify_data` | ☑ |
| 8 | Reguła zakresu z min > max albo tekstem w polu liczby | Komunikat „Niepoprawne parametry” z poprawnym formatem | `test_invalid_parameters_are_rejected` | ☑ |
| 9 | Braki: strategia „średnia” dla kolumny tekstowej | Komunikat, że strategia wymaga kolumny liczbowej | `test_cleaning.py::test_mean_on_text_column_is_rejected` | ☑ |
| 10 | „Uruchom cały pipeline” | 29 operacji w dzienniku, 20 504 rekordów, 0 braków | `test_config_pipeline_cleans_loaded_file` | ☑ |
| 11 | „Reset do danych surowych” | Dane wracają do 20 840 rekordów bez ponownego wczytania pliku; dziennik zachowuje historię | `test_operation_updates_log_and_reset` | ☑ |
| 12 | Wykres: rodzaj „wykres punktowy”, X = Y = ta sama kolumna → „Sprawdź parametry” | Komunikat „Oś X i oś Y muszą być różnymi kolumnami”, status „✗ Wykres zablokowany” | `test_invalid_chart_is_blocked_with_message` | ☑ |
| 13 | Wykres słupkowy, X = `MedInc` bez podziału na grupy | Komunikat o zbyt wielu kategoriach z podpowiedzią „ustaw podział na przedziały” | `test_visualization.py::test_invalid_charts_are_blocked_with_message` | ☑ |
| 14 | Zmiana rodzaju wykresu | Listy X/Y/kolor zawierają tylko kolumny poprawne dla tego wykresu; nieużywane pola są wyłączone; kolumny stałe i tekstowe nie pojawiają się w listach liczbowych | `test_visualization.py::test_valid_columns_for_gui_lists` | ☑ |
| 15 | Operacja przed wczytaniem pliku | Komunikat „Najpierw wczytaj plik CSV” | `test_operations_without_data_give_clear_message` | ☑ |
| 16 | Nieprzewidziany wyjątek w obsłudze zdarzenia | Okno „Nieoczekiwany błąd”, aplikacja działa dalej | `test_unexpected_error_is_reported_not_fatal` | ☑ |

### Wykres w oknie i eksport

| # | Scenariusz | Oczekiwany rezultat | Test automatyczny | Ręcznie |
|---|---|---|---|---|
| 17 | Wykres → histogram `MedInc` → „Rysuj wykres” | Wykres w oknie z paskiem narzędzi (przybliżanie, przesuwanie); „Zapisz wykres…” staje się aktywne | `test_chart_is_embedded_and_previous_canvas_removed` | ☑ |
| 18 | Narysuj drugi wykres (np. punktowy) | Nowy wykres **zastępuje** poprzedni — w podglądzie jest dokładnie jeden canvas | `test_chart_is_embedded_and_previous_canvas_removed` | ☑ |
| 19 | Wyczyść wybór kolumny / wybierz niepoprawne parametry → „Rysuj wykres” | Komunikat z przyczyną; poprzedni wykres zostaje w oknie | `test_invalid_chart_keeps_previous_preview` | ☑ |
| 20 | Przy narysowanym wykresie wykonaj operację czyszczenia | Wykres rysuje się ponownie („↻ Wykres odświeżony po zmianie danych”); po wczytaniu innego pliku podgląd jest czyszczony | `test_chart_follows_data_changes` | ☑ |
| 21 | „Zapisz wykres…” jako PNG, PDF i SVG | Pliki otwierają się w przeglądarce obrazów / PDF | `test_exported_chart_can_be_opened`, `test_save_from_window_and_write_error` | ☑ |
| 22 | Po pipeline: „Zapisz CSV…” → otwórz zapisany plik w aplikacji | Pasek stanu: „… rekordów × … kolumn (sprawdzono ponownym odczytem)”; ponowne wczytanie daje 20 504 × 15 | `test_exported_csv_reloads_with_same_content` | ☑ |
| 23 | „Zapisz raport…” jako `.md` i jako `.csv` | `.md` — raport zmian (podsumowanie przed/po, dziennik, profil); `.csv` — dziennik operacji | `test_report_md_and_audit_csv` | ☑ |
| 24 | Zapis do katalogu tylko do odczytu albo do pliku otwartego w Excelu | Okno „Błąd pliku” z podpowiedzią „wybierz inny katalog lub zamknij plik…”; dane nienaruszone | `test_write_error_gives_message_with_hint`, `test_save_from_window_and_write_error` | ☑ |
| 25 | Zapis z nieobsługiwanym rozszerzeniem (np. `wykres.jpg`, `dane.xlsx`) | Komunikat z listą dozwolonych formatów; żaden plik nie powstaje | `test_wrong_export_name_is_rejected` | ☑ |
| 26 | „Zapisz wykres…” zanim cokolwiek narysowano | Przycisk nieaktywny; wywołane z kodu → komunikat „Najpierw narysuj wykres” | `test_save_from_window_and_write_error` | ☑ |
| 27 | Wczytaj zbiór referencyjny i otwórz zakładkę Wykres przed czyszczeniem | Listy nie zawierają `MedInc`, `HouseAge`, `Population`, `MedHouseVal`; pod formularzem podpowiedź, że te kolumny mają błędne wpisy i trzeba je przekonwertować (pipeline / „Konwertuj”); po konwersji kolumny pojawiają się na listach | `test_text_columns_with_invalid_tokens_are_explained` | ☑ |

Przykładowe pliki z eksportu (te same funkcje co przyciski w oknie): `output/gui/`.

Wynik ostatniego uruchomienia testów automatycznych: **158 testów, 158 zaliczonych**
(w tym 9 testów okna Tk).

## Brak ukrytych zmiennych globalnych

- Stan aplikacji to jeden obiekt `AppController`, tworzony w `main()` i przekazywany do okna.
  Dane trzyma `DataSession` (surowe + bieżące + dziennik) wewnątrz kontrolera.
- Zakładki dostają kontroler i obiekt wykonujący akcje (`MainWindow.run`) przez konstruktor.
- Na poziomie modułów są wyłącznie stałe (np. opisy strategii). Test
  `test_controllers_do_not_share_state` potwierdza, że dwa kontrolery są od siebie niezależne.
- Odświeżanie: kontroler po każdej zmianie wywołuje subskrybentów (`subscribe`), a okno odświeża
  wszystkie zakładki. Nie ma ręcznego „pamiętania”, które kontrolki trzeba zaktualizować.
