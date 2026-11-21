# Lab. 7 — wykresy i wnioski

Zbiór: `data/raw/california_housing_projekt2.csv` (20 840 rekordów surowych → 20 504 po
czyszczeniu). Wykresy generuje `python -m studio.charts_cli data/raw/california_housing_projekt2.csv`;
wszystkie pliki są w [`output/charts/`](../output/charts/) w formatach PNG i SVG.

> Każdy rekord to **grupa bloków spisowych** (obszar), a nie pojedynczy dom. Wnioski dotyczą
> obszarów — przenoszenie ich na pojedyncze gospodarstwa byłoby błędem ekologicznym.

## 1. Zestaw wykresów

| Plik | Typ | Co pokazuje |
|---|---|---|
| `hist_medinc` | histogram, przed/po | wartości ujemne i sztuczne wartości 30–58 przed czyszczeniem; po — rozkład prawoskośny 0,5–15 |
| `hist_medhouseval` | histogram, przed/po | wartości ujemne przed; po — wyraźny „słupek” przy 5,0 (górna granica w źródle) |
| `hist_aveoccup_trim` | histogram, przed/po | widok przycięty do percentyli 1–99 (liczba ukrytych punktów w podtytule) |
| `scatter_geo` | punktowy, przed/po | współrzędne 95°/190° przed czyszczeniem; po — kształt Kalifornii |
| `scatter_medinc_medhouseval` | punktowy, przed/po | współzmienność dochodu i wartości domu, pozioma linia obcięcia przy 5,0 |
| `scatter_medinc_outliers` | punktowy z kolorem | obserwacje oznaczone regułą IQR (dochód > 8,1) — oznaczone, nie usunięte |
| `box_medinc` | pudełkowy, przed/po | skala 0–60 przed vs 0–15 po |
| `box_medhouseval_by_age` | pudełkowy w grupach | wartość domu w 5 grupach wieku budynków |
| `bar_medhouseval_by_income` | słupkowy, przed/po | średnia wartość domu w 5 równolicznych grupach dochodu |
| `bar_count_by_age` | słupkowy | liczność grup wieku budynków |
| `bar_quality_before_after` | słupkowy pogrupowany | problematyczne komórki w każdej kolumnie: 1 214 → 0 |
| `corr_pearson_before_after`, `corr_spearman_before_after` | mapa korelacji | macierze przed i po ze wspólną skalą −1…1 |

Zasady wspólne dla wszystkich wykresów: tytuł, opis osi z jednostką, podtytuł z liczbą obserwacji;
kolor pomarańczowy = dane przed czyszczeniem, niebieski = po (stałe przypisanie we wszystkich
wykresach); paleta rozróżnialna także przy zaburzeniach widzenia barw (kolor nigdy nie jest
jedynym nośnikiem informacji — panele są podpisane).

## 2. Co zmieniło czyszczenie

- **Korelacja szerokości i długości geograficznej: r = −0,23 → −0,92.** Dziesięć rekordów ze
  współrzędnymi 95° i 190° wystarczyło, by Pearson „zgubił” bardzo silną zależność. Spearman
  (rangowy) dawał −0,88 zarówno przed, jak i po — jest odporny na pojedyncze wartości skrajne.
- **Dochód a wartość domu: r = 0,56 → 0,68.** Wartości ujemne i sztuczne dochody 30–58
  zaniżały korelację.
- **Pary z liczbą pokoi i liczbą osób w gospodarstwie** (np. pokoje a dochód 0,05 → 0,43,
  pokoje a sypialnie 0,15 → 0,49, osoby a wartość domu 0,00 → −0,24) — przed czyszczeniem
  kilkadziesiąt niemożliwych średnich (do 553 pokoi i 4 849 osób na gospodarstwo) sprowadzało
  Pearsona prawie do zera. Szczegóły w p. 4.
- **Spearman praktycznie się nie zmienił** (wszystkie pary ±0,01) — korelacja rangowa
  od początku nie reagowała na pojedyncze wartości skrajne.

## 3. Interpretacja korelacji (po czyszczeniu)

Korelacja opisuje **współzmienność**, nie przyczynę. Dla każdej pary podaję możliwe
wyjaśnienia alternatywne.

1. **Szerokość a długość geograficzna (r = −0,92).** To nie jest zależność „ekonomiczna”, tylko
   kształt stanu: Kalifornia rozciąga się z północnego zachodu na południowy wschód, więc
   obszary położone dalej na północ leżą zwykle dalej na zachód. Korelacja wynika z geometrii
   próby.
2. **Mediana dochodu a wartość domu (r = 0,68 Pearson, 0,67 Spearman).** Obszarom o wyższym
   dochodzie towarzyszą zwykle droższe domy: średnia wartość rośnie od 1,19 (×100 000 USD)
   w najniższej grupie dochodu do 3,34 w najwyższej (`bar_medhouseval_by_income`).
   **Nie wynika z tego, że wzrost dochodów podnosi ceny domów.** Kierunek może być odwrotny
   (drogie okolice przyciągają zamożnych mieszkańców — selekcja), a obie zmienne mogą zależeć
   od trzeciego czynnika: położenia (bliskość wybrzeża, dużych miast, miejsc pracy).
   Dodatkowo obie zmienne są **obcięte** w źródle (wartość domu przy 5,0 — 985 rekordów,
   dochód przy 15,0 — 51 rekordów), co zaniża r przy wysokich wartościach.
3. **Wiek budynków a populacja (r = −0,29, słaba).** Starsza zabudowa współwystępuje z mniejszą
   populacją obszaru. Prawdopodobne wyjaśnienie: nowe osiedla na obrzeżach miast są wydzielane
   jako duże, ludne grupy bloków — to cecha sposobu podziału na obszary, nie skutek wieku domów.
4. **Liczba pokoi a liczba sypialni (r = 0,49, umiarkowana).** Ta korelacja wynika z **budowy
   samych zmiennych**: sypialnie są częścią pokoi, a obie średnie zależą od wielkości mieszkań
   w obszarze. Nie jest to odkryta zależność między dwoma niezależnymi zjawiskami.
5. **Liczba osób w gospodarstwie a wartość domu (r = −0,24, słaba).** W obszarach z większą
   liczbą osób na gospodarstwo domy są zwykle tańsze. Możliwe wyjaśnienia bez związku
   przyczynowego: niższe dochody (więcej osób dzieli koszty mieszkania) albo położenie poza
   drogimi aglomeracjami.
6. **Wiek budynków a wartość domu (Pearson 0,11, bardzo słaba).** Mediany w grupach wieku są
   niemal równe (1,67–1,98, `box_medhouseval_by_age`); rozrzut wewnątrz grup jest dużo większy
   niż różnice między nimi. Brak liniowej współzmienności nie wyklucza zależności lokalnych.

## 4. Wartości skrajne: kiedy błąd, a kiedy tylko rzadka wartość

W pierwszej wersji pipeline'u wszystkie wartości odstające były jedynie **oznaczane**.
Analiza korelacji pokazała problem: dla pary **liczba pokoi a dochód** Pearson wynosił
**0,06**, a Spearman **0,64**. Przyczyną było kilkadziesiąt wartości `AveRooms` do 553
i `AveOccup` do 4 849.

Te kolumny to **średnie na jedno gospodarstwo domowe**. Średnio ponad 50 pokoi albo ponad 20
osób na gospodarstwo nie opisuje żadnego realnego gospodarstwa — to błąd albo artefakt
liczenia średniej w obszarze z kilkoma gospodarstwami i dużą liczbą miejsc zbiorowych
(akademiki, zakłady karne, ośrodki). Dlatego dodałem reguły zakresu **`AveRooms` ≤ 50**
i **`AveOccup` ≤ 20** (akcja `set_nan`, potem imputacja medianą, jak przy innych wartościach
niemożliwych). Objęły 29 i 30 rekordów (ok. 0,3% zbioru): wszystkie sztucznie dodane wartości
oraz kilkanaście prawdziwych anomalii z oryginalnego zbioru (np. 1 243 osoby na gospodarstwo),
których również nie da się interpretować jako średniej dla gospodarstwa.

Progi są okrągłymi, hojnymi granicami wynikającymi ze znaczenia kolumn, a nie dopasowaniem
do konkretnych błędnych wartości. Pozostałe obserwacje odstające (np. 514 rekordów
`AveRooms` i ponad tysiąc w innych kolumnach według IQR) są nadal tylko **oznaczane**:
to prawdziwe, rzadkie wartości w skośnych rozkładach, a ich usunięcie zafałszowałoby dane.

Efekt: Pearson dla pokoi i dochodu wzrósł z 0,05 do **0,43**, a Spearman pozostał równy
**0,64** przed i po. Wniosek metodyczny: przy danych z wartościami skrajnymi warto zestawiać
Pearsona ze Spearmanem — duża różnica między nimi sygnalizuje, że wynik zależy od kilku obserwacji.

## 5. Ograniczenia

- Dane zagregowane (mediany i średnie dla obszarów) — zależności dla pojedynczych domów mogą być inne.
- Obcięcie wartości (5,0 i 15,0) zniekształca rozkłady i korelacje przy górnych wartościach.
- Korelacja Pearsona wykrywa tylko zależności liniowe; brak korelacji ≠ brak związku.
- Imputacja medianą (Lab. 6) dotyczy < 1% rekordów w każdej kolumnie, ale nieznacznie
  zawęża rozkłady.
