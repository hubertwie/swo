# Lab 4: neuron w sprzęcie — sprawozdanie zespołu ___ (grupa ___)

Na UPEL jedno archiwum .zip na zespół: ten plik uzupełniony + `siec_sek.v` (+ `przemiatanie.png`); nazwiska w nazwie archiwum. Tabele i przewidywanie wypełnij na zajęciach; odpowiedzi ❓ możesz dopisać w domu, do terminu.

## A. Sieć z jednym MAC-iem

Moje przewidywanie liczby taktów na cyfrę (pytanie 1, **przed** testem), z rachunkiem: ___

Test `test_siec.py`: `TESTS=3 PASS=3`; taktów na cyfrę: 2494. Test `test_siec.py rown`: taktów na cyfrę: 380.

Odpowiedzi ❓ A (1–4):

## B. Synteza (`raport.py tabela`)

| wariant | komórki (z 5280) | FF | LUT | CARRY | DSP (z 8) | BRAM (z 30) | Fmax [MHz] | takty | liczenie przy 12 MHz | liczenie przy Fmax |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 MAC (siec_sek), DSP | 1499 | 635 | 1296 | 200 | 1 | 7 | 22.6 | 2494 | 207.8 µs | 110.4 µs |
| 1 MAC (siec_sek), LUT-y | 1722 | 635 | 1551 | 228 | 0 | 7 | 22.3 | 2494 | 207.8 µs | 111.8 µs |
| 8 MAC (siec_cyfry), DSP | 1849 | 835 | 1438 | 197 | 8 | 10 | 22.2 | 380 | 31.7 µs | 17.1 µs |
| 8 MAC (siec_cyfry), LUT-y | 3666 | 835 | 3512 | 421 | 0 | 10 | 21.2 | 380 | 31.7 µs | 17.9 µs |

Odpowiedzi ❓ B (5–7):

## C. Płytka

**Przewidywanie (zapisane przed pomiarem, godzina: ___):**

| | moja sieć (1 MAC) | płytka R (8 MAC) |
|---|---|---|
| transmisja [ms] | | |
| liczenie [ms] | | |
| USB + system [ms] (założenie) | | |
| **razem [ms]** | | |

Przewiduję różnicę: ___ ms, czyli ___ % czasu odpowiedzi.

Bitstream na płytce: własny `siec_<inicjały>.bin` / ~~prowadzącego~~ (skreśl). System i laptop: ___. Port: ___.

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

Wiersz w tablicy wyników wpisany: tak / nie (dla płytki R: tak / nie).

Odpowiedzi ❓ C (8–9):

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

## Dodatkowe (jeśli robione)

Które: ___. Liczby / wydruki / wyjaśnienie:

## Co nie zadziałało, ile czasu zajęło co

(Pomaga mi ustawić następne zajęcia: ile minut luka A1, ile A2, ile czekania przy stanowisku.)
