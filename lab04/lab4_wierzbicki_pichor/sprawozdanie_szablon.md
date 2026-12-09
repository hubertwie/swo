# Lab 4: neuron w sprzęcie — sprawozdanie zespołu Hubert Wierzbicki, Maria Pichór (grupa 2)

Na UPEL jedno archiwum .zip na zespół: ten plik uzupełniony + `siec_sek.v` (+ `przemiatanie.png`); nazwiska w nazwie archiwum. Tabele i przewidywanie wypełnij na zajęciach; odpowiedzi ❓ możesz dopisać w domu, do terminu.

## A. Sieć z jednym MAC-iem

Moje przewidywanie liczby taktów na cyfrę (pytanie 1, **przed** testem), z rachunkiem: 32\*(64+3) + 10\*(32+3) = 2494.

Test `test_siec.py`: `TESTS=3 PASS=3`; taktów na cyfrę: 2494. Test `test_siec.py rown`: taktów na cyfrę: 380.

Odpowiedzi ❓ A (1–4):
1. Na neuron warstwy 1: 32\*(64+3) =2144, na neuron warstwy 2: 10\*(32+3) = 350, w sumie 2494 takty. Na takty składają się mnożenie (64\*32+32\*10 = 2368) i narzut automatu (32\*3+10\*3 = 126). Test wyszedł zgodnie z obliczeniami. Wersja z 8 MACami potrzebuje 380 taktów (przyspieszenie 6,5x).
2. Bez opóźnienia licz włączyłby się o jeden takt za wcześnie (gdy z pamięci idą jeszcze nieaktualne dane) i wyłączył o jeden takt za wcześnie (gdy pojawia się ostatnia waga). Przez to układ zsumowałby 63 pierwsze pary wag i wejść, ale pominąłby ostatnią parę. Jest to najgorszy błąd, ponieważ większość iloczynów liczona jest poprawnie, więc błąd jest trudny do wykrycia.
3. Gdyby wejście miało 8 bitów ze znakiem, liczba 200 (która w zapisie binarnym zaczyna się od jedynki) zostałaby potraktowana jako wartość ujemna, czyli -56. Zepsułoby to wyłącznie drugą warstwę sieci (gdzie aktywacje mieszczą się w przedziale 0–255), podczas gdy pierwsza warstwa działałaby poprawnie, bo jasności pikseli na wejściu nie przekraczają 127. Test 1 by tego nie wykrył, ponieważ sprawdza on tylko wyjście z pierwszej warstwy, która używa wyłącznie małych liczb.
4. Po przesunięciu o 6 miejsc w prawo (czyli podzieleniu na 2^6=64) 11201 daje 175, dlatego dla danych ze zbioru nasycenie do 255 nigdy nie zadziała. Zabezpieczenie to chroni układ przed danymi spoza zbioru (np. gdy w trybie rysuj użytkownik narysuje bardzo grubą linię maksymalnie pobudzającą neuron), gdzie wynik mógłby przekroczyć 255. Bez tego przycięcia doszłoby do przepełnienia i tzw. zawinięcia się 8-bitowej liczby (np. z 260 zrobiłoby się 4), przez co silne pobudzenie neuronu zamieniłoby się w niemal zerowe.

## B. Synteza (`raport.py tabela`)

| wariant | komórki (z 5280) | FF | LUT | CARRY | DSP (z 8) | BRAM (z 30) | Fmax [MHz] | takty | liczenie przy 12 MHz | liczenie przy Fmax |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 MAC (siec_sek), DSP | 1499 | 635 | 1296 | 200 | 1 | 7 | 22.6 | 2494 | 207.8 µs | 110.4 µs |
| 1 MAC (siec_sek), LUT-y | 1722 | 635 | 1551 | 228 | 0 | 7 | 22.3 | 2494 | 207.8 µs | 111.8 µs |
| 8 MAC (siec_cyfry), DSP | 1849 | 835 | 1438 | 197 | 8 | 10 | 22.2 | 380 | 31.7 µs | 17.1 µs |
| 8 MAC (siec_cyfry), LUT-y | 3666 | 835 | 3512 | 421 | 0 | 10 | 21.2 | 380 | 31.7 µs | 17.9 µs |

Odpowiedzi ❓ B (5–7):
5. Bloki DSP przejmują tylko mnożenie, więc pozostałe 1 499 komórek w wersji 1-MAC (oraz 1 849 w wersji 8-MAC) zajmują pozostałe moduły układu: odbiornik i nadajnik UART, automat stanów, liczniki adresów, układ postprocessingu (dodawanie biasu, ReLU, przesunięcie, saturacja do 255) oraz komparator argmax. Różnica między wersją 8-MAC a 1-MAC (350 komórek) wynika głównie z dodatkowych 7 akumulatorów (ok. 200 przerzutników więcej) oraz logiki rozdzielającej dane. W wersji 8-MAC przy odczycie wyników trzeba wybrać jeden z 8 akumulatorów za pomocą multipleksera 8-do-1 co kosztuje około 70-100 komórek logicznych.
6. Wszystkie 2 368 wag po 8 bitów zajmują razem 18 944 bity, więc teoretycznie mieszczą się w minimum 5 blokach po 4 096 bitów. Wersja z 1 MAC-iem rzeczywiście zużywa 5 bloków na wagi (plus 2 na piksele i aktywacje, co daje 7 z tabeli), bo w jednym takcie pobiera tylko jedną wagę. Wersja z 8 MAC-ami potrzebuje ich więcej (aż 8 na wagi, czyli 10 łącznie), ponieważ musi pobrać 8 wag naraz w jednym takcie - a żeby złożyć tak szerokie połączenie z wąskich bloków pamięci, część miejsca w środku pozostaje niewykorzystana.
7. Przy zwykłym zegarze 12 MHz układ z 1 MAC-iem liczy cyfrę w 207,8 µs (ok. 4 812 cyfr na sekundę), a z 8 MAC-ami w 31,7 µs (ok. 31 546 cyfr na sekundę). Przy maksymalnej częstotliwości FMax(ok. 22 MHz) czas ten skraca się mniej więcej o połowę - do 110,4 µs (ok. 9 058 cyfr/s) dla 1 MAC-a i 17,1 µs (ok. 58 480 cyfr/s) dla 8 MAC-ów. Porównując wiersze z blokami DSP i bez nich (1,722 - 1,499 = 223), widać, że jedna mnożarka zbudowana ze zwykłych komórek logicznych kosztuje około 223-227 komórek, co zgadza się z wynikami z lab 3.

## C. Płytka

**Przewidywanie (zapisane przed pomiarem, godzina: 19:30):**

| | moja sieć (1 MAC) | płytka R (8 MAC) |
|---|---|---|
| transmisja [ms] | 9.29 | 9.29 |
| liczenie [ms] | 0.21 | 0.03 |
| USB + system [ms] (założenie) | 6.00 | 6.00 |
| **razem [ms]** | **15.50** | **15.32** |

Przewiduję różnicę: 0,18 ms, czyli 1,2 % czasu odpowiedzi.

Bitstream na płytce: własny `siec_<inicjały>.bin` / ~~prowadzącego~~ (skreśl). System i laptop: Windows, ASUS TUF Gaming A15 FA506II (Ryzen 5 4600H, 8 GB RAM). Port: COM9.

Wydruk `python cyfry_lab4.py test` (moja sieć), od linii „200 cyfr” do linii `TABLICA` włącznie:

```
port COM9; rozgrzewka (5 cyfr)...
układ: 1 MAC w DSP (siec_sek, lab 4); model do porównania: model_sek.npz (wagi 8-bitowe)

200 cyfr: trafność układu 193/200; wyniki co do bitu zgodne z NumPy: 200/200
taktów na cyfrę w układzie: [2494]
czas odpowiedzi: mediana 15.58 ms, min 11.93, max 17.03; przepustowość 63 cyfr/s
liczenie w układzie: 2494 taktów = 207.8 µs · port szeregowy (107 bajtów): 9.29 ms · USB + system: 6.09 ms · razem 15.58 ms
udział liczenia w czasie odpowiedzi: 1.3 %
Mediana powyżej 13 ms: najpewniej sterownik USB czeka na zapełnienie paczki (latency timer FTDI, domyślnie 16 ms na Windows); W4, slajd „Pokaz 4: co widać”. Wynik jest poprawny: to też jest pomiar.
TABLICA;FPGA;IceBreaker iCE40UP5K, 1 MAC w DSP (siec_sek, lab 4), 12 MHz, przez UART 115200, Windows;wsad=1;opoznienie_us=15582;przepustowosc_1_s=63;liczenie_us=207,8;transmisja_us=9288;reszta_us=6086
```

Wydruk `python cyfry_lab4.py test` (płytka R, ten sam laptop):

```
port COM9; rozgrzewka (5 cyfr)...
układ: 8 MAC w DSP (siec_cyfry, pokaz 4); model do porównania: wagi_int8.npz (wagi 8-bitowe)

200 cyfr: trafność układu 193/200; wyniki co do bitu zgodne z NumPy: 200/200
taktów na cyfrę w układzie: [380]
czas odpowiedzi: mediana 15.62 ms, min 13.36, max 16.55; przepustowość 63 cyfr/s
liczenie w układzie: 380 taktów = 31.7 µs · port szeregowy (107 bajtów): 9.29 ms · USB + system: 6.30 ms · razem 15.62 ms
udział liczenia w czasie odpowiedzi: 0.2 %
Mediana powyżej 13 ms: najpewniej sterownik USB czeka na zapełnienie paczki (latency timer FTDI, domyślnie 16 ms na Windows); W4, slajd „Pokaz 4: co widać”. Wynik jest poprawny: to też jest pomiar.
TABLICA;FPGA;IceBreaker iCE40UP5K, 8 MAC w DSP (siec_cyfry, pokaz 4), 12 MHz, przez UART 115200, Windows;wsad=1;opoznienie_us=15615;przepustowosc_1_s=63;liczenie_us=31,7;transmisja_us=9288;reszta_us=6295
```

Wiersz w tablicy wyników wpisany: tak / ~~nie~~ (dla płytki R: tak / ~~nie~~).

Odpowiedzi ❓ C (8–9):
8. Zmierzone czasy różnią się od przewidzianych o +0,08 ms oraz +0,30 ms. Liczenie i transmisja zgadzają się z rachunkiem, więc całą różnicę tłumaczy składowa USB + system (wyszła 6,09 ms i 6,30 ms zamiast założonych 6,00 ms). Samo liczenie to 1,3 % czasu odpowiedzi dla 1 MAC-a i 0,2 % dla 8 MAC-ów.
9. Różnica median (-0,04 ms) nie zgadza się z różnicą z taktów (płytka R powinna być szybsza), wyszła minimalnie ujemna. Zysk ginie w dużym rozrzucie pomiarów (kilka ms między min a max) oraz przez sterownik USB na Windowsie, który wstrzymuje małe paczki danych. Przy porcie szeregowym 8 MAC-ów nie ma więc to sensu, ale gdyby piksele trafiały prosto na nóżki, to wąskim gardłem byłoby liczenie i 8 MAC-ów dałoby pełne znaczne przyspieszenia.

## D. Cena bitu (`przemiatanie.py`)

(tabela z wydruku; wykres `przemiatanie.png` w archiwum)
| bity wag B | K | trafność /200 | zgodność z float32 /200 | słowo pamięci [bity] | bity pamięci wag | bloki BRAM na wagi |
|---|---|---|---|---|---|---|
| 8 | 6 | 193 | 200 | 8 | 18944 | 5 |
| 7 | 5 | 193 | 200 | 8 | 18944 | 5 |
| 6 | 4 | 193 | 200 | 6 | 14208 | 4 |
| 5 | 3 | 194 | 199 | 6 | 14208 | 4 |
| 4 | 2 | 193 | 200 | 4 | 9472 | 3 |
| 3 | 1 | 188 | 195 | 4 | 9472 | 3 |
| 2 | 0 | 82 | 81 | 2 | 4736 | 2 |

Odpowiedzi ❓ D (10–11):
10. Sieć zaczyna trochę tracić przy 3 bitach (188/200), a wyraźniejsza zmiana zaczyna się przy 2 bitach gdzie jest tylko 82/200. To dokładnie ta sama krzywa co linia ze slajdu na wykłądzie, bo używamy tej samej sieci z lab 1, tych samych cyfr i stałych aktywacji. Przy 2 bitach jest tak źle, bo przyjmuje ona co najwyżej 4 różne wartości (−2, −1, 0, 1), a to niszczy proporcje pomiędzy wagami.
11. Wagi 4-bitowe zmniejszyłyby pamięć wag (z 5 do 3 BRAM) oraz mnożarkę z LUT-ów (jej koszt rośnie jak B^2, więc zmniejszenie wag z 8 do 4 bitów przy 8-bitowym wejściu zmniejsza ją dwukrotnie). Nie zmieniłaby soę liczba bloków DSP ani reszta układu. Przesunięcie K spada z 6 do 2, bo 4-bitowe wagi całkowite są 16 razy mniejsze niż 8-bitowe.

## Dodatkowe (jeśli robione)

Które: ___. Liczby / wydruki / wyjaśnienie:

## Co nie zadziałało, ile czasu zajęło co

(Pomaga mi ustawić następne zajęcia: ile minut luka A1, ile A2, ile czekania przy stanowisku.)
A1 - 25 min
A2 - 20 min
B - 5 min
C - 15 min (nie trzeba było czekać na płytkę)
D - 5 min
