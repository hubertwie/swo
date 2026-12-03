# Lab 3: pierwszy układ — sprawozdanie zespołu Hubert Wierzbicki, Maria Pichór (grupa 2)

Na UPEL jedno archiwum .zip na zespół: ten plik uzupełniony + `blink.v`, `mac.v`, `mac_potok.v`; nazwiska w nazwie archiwum. Tabele wypełnij na zajęciach; odpowiedzi ❓ możesz dopisać w domu, do terminu.

## A. blink

| BITY | FF | LUT | CARRY | komórki | Fmax [MHz] |
|---|---|---|---|---|---|
| 24 | 24 | 26 | 22 | 29 | 79.74 |
| 22 | 22 | 24 | 20 | 27 | 83.44

Wgrane na stanowisku: __tak__ / ~~nie~~ (kto potwierdził: ___). Okres migania zielonej diody przy BITY = 24: 1,398 s (rachunek: 2^BITY / 12 MHz = 1,3981013333).

Odpowiedzi ❓ A:

1. Operację realizuje fizyczny układ sprzętowy. Dzieje się to przy każdym narastającym zboczu sygnału CLK zgodnie z taktowaniem
2. Czas to liczba taktów podzielona przez częstotliwość w hercach, więc dla Dla 24 to jest $2^{23} / 12000000 \approx$ 0,7s; a dla 22 będzie to 0,175s
3. Przy BITY = 24 układ ma 24 przerzutniki, a przy BITY = 22 ma ich 22. Zmienna reg [BITY-1:0] przekłada się na sprzęt: każdy bit tego rejestru to jeden fizyczny przerzutnik w krzemie
4. Gdyby zegar płytki był wyższy niż Fmax to sygnał nie zdążyłby przejść przez bramki i ustabilizować się przed kolejnym taktem. Do rejestrów wpisałyby się błędne wartości. Najdłuższa ścieżka to łańcuch przeniesień w sumatorze +1, który musi przejść przez wszystkie bity licznika
5. Bitstream to nie kod, tylko konfiguracja całej matrycy układu FPGA. Określa on stan każdego przełącznika, przewodów i tablic LUT. Nieużywae zasoby są konfigurowane jako wyzerowane, więc rozmiar bitstreamu jest zawsze ten sam

## B. MAC

Test `test_mac.py`: __OK__ / ~~nie~~. Test `test_mac.py potok`: __OK__ / ~~nie~~.

| wariant | komórki (z 5280) | FF | LUT | CARRY | DSP (z 8) | BRAM | Fmax [MHz] |
|---|---|---|---|---|---|---|---|
| mac, W=8, LUT-y | 281 | 98 | 249 | 41 | 0 | 0 | 28.4 |
| mac, W=8, DSP | 120 | 98 | 84 | 31 | 1 | 0 | 65.6 |
| mac_potok, W=8, LUT-y | 281 | 115 | 249 | 41 | 0 | 0 | 40.0 |
| mac_potok, W=8, DSP | 124 | 99 | 56 | 0 | 1 | 0 | 96.9 |

Odpowiedzi ❓ B:

6. Iloczyn dwóch liczb 8-bitowych wymaga 16 bitów. Skoro sumujemy 64=2^6 takie iloczyny, potrzebujemy dodatkowych 6 bitów. Zatem minimum wynosi 16+6=22 bity. acc ma 32 bity jako zapas (najmniejsza potega dwójki większa od liczby 22).
7. Przypisanie <= gwarantuje, że wszystkie rejestry zaktualizują się równocześnie przy danym takcie w przeciwieństwie do = które działa sekwencyjnie. Rejestr "niżej" w kodzie odczytałby od razu nową wartość rejestru "wyżej", zamiast tej starej z poprzedniego taktu, co całkowicie zaburzyłoby działanie równoległego układu i usunęło fizyczne rejestry w syntezie.
8. Przy tym samym zegarze wersja z potokiem przyjmują tyle samo par (w, x) na sekundę (czyli jedną parę na takt zegara) = przepustowość. Wersja z potokiem zwraca wynik o 1 takt zegara później = opóźnienie.
9. Różnica wynosi 161 komórek. Producent „odlewa” mnożarki na stałe w krzemie, ponieważ mnożenie zrealizowane na uniwersalnych tablicach LUT jest bardzo kosztowne, przez co układ zajmuje dużo powierzchni krzemu.
10. Zegar nie wzrósł dwukrotnie, bo podział nie rozkłada pracy po równo: w wersji z LUT-ów to skomplikowana mnożarka (a nie sumator) pozostaje najwolniejszą ścieżką i nadal ogranicza prędkość do 40 MHz. W wariancie z DSP dodanie rejestru po mnożeniu pozwoliło przenieść sumator akumulatora z wolniejszych komórek logicznych (CARRY spada z 31 do 0) bezpośrednio do wnętrza szybkiego bloku DSP.
11. Po odjęciu nakładki pomiarowej (ok. 70 komórek) sama jednostka MAC zajmuje około 211 komórek, więc w całym układzie zmieści się ich maksymalnie 25 (5280/ 211 to ok. 25). Oznacza to, że wszystkie 32 neurony warstwy 64 -> 32 nie zmieszczą się obok siebie na samych LUT-ach i będą musiały dzielić między siebie mniejszą liczbę jednostek (lub dodatkowo wspomóc się blokami DSP).  

## Dodatkowe (jeśli robione)

Które: ___. Tabela / wykres / pomiar:

Wiersz FPGA (jeśli robiony): przewidywanie zapisane **przed** pomiarem (rachunek): ___ ms; zmierzona mediana: ___ ms; skąd różnica:

## Co nie zadziałało / ile czasu zajęło co

Najwięcej czasu zajęły kłopoty ze środowiskiem, domyślny python blokował cocotb (błąd dostępu do pliku .dll). Konieczna była zmiana wersji pythona i nowy venv. Poza tym samo pisanie kodu i testy poszły już sprawnie i bez błędów.
