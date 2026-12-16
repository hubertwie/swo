# Lab 5: sprawozdanie

**Zespół (inicjały jak w tablicy wyników):** HW+MP · **Grupa:** 2· **Data zajęć:** 15.12.2026
**Laptop:** system operacyjny Windows, Python 3.9.13 · **Płytka nr:** 1 · **Gniazdo:** __USB__ / ~~UART~~ · **Port:** COM10
**Miernik USB:** __własny pomiar__ / ~~odczyt od zespołu ___~~ (wariant n, zegar 240 MHz)


## A2. Przewidywanie (wypełnione PRZED `warianty`; godzina zapisu: 19:00)

| Wariant | Taktów na MAC (założenie) | Taktów na cyfrę (rachunek) | Czas przy 240 MHz |
|---|---|---|---|
| `i` int8 w C | 4 | 9 472 | 39,5 µs|
| `f` float32 |4 | 9 472 | 39,5 µs|
| `n` ESP-NN: warstwa 1 0,45 taktu/MAC × 2 048 + warstwa 2 jak `i` | 0,93| 0,45 * 2048 + 4 * 320 = 2 202| 9,2 µs|

dla i: zakres 3-6 taktów/MAC - przyjmuje 4.
dla f: przewidujemy taki sam czas odpowiedzi co dla i
Przewidywane przyspieszenie `n` względem `i` (Amdahl): 4,3x. Przewidywany czas odpowiedzi przez USB na jedną cyfrę: 3 ms (gniazdo USB).

## B. Cztery warianty (`python cyfry_lab5.py warianty`, 240 MHz, 50 cyfr)

| w | trafne | zgodne z NumPy | takty (mediana) | taktów na MAC | µs |
|---|---|---|---|---|---|
| f | 50/50 | 50/50 | 14001 | 5.91 | 60.5 |
| i | 50/50 | 50/50 | 17706 | 7.48 | 75.0 |
| a | 50/50 | 50/50 | 26838 | 11.33 | 114.0 |
| n | 50/50 | 50/50 | 5887 | 2.49 | 27.0 |

Wydruk `python cyfry_lab5.py test --wariant n` (200 cyfr), w całości:

```
Płytka odpowiada na porcie COM10
I lab5 1.3 idf=v5.5.6 chip=ESP32-S3 rev=0.2 rdzenie=2 zegar_mhz=240 wariant=n wagi=flash przerwania=wl gpio=4 flash_MB=2 esp_nn=zoptymalizowany tick_hz=100 usb=tak
  50/200 cyfr…
  100/200 cyfr…
  150/200 cyfr…
  200/200 cyfr…

Wariant n (int8, ESP-NN zoptymalizowany PIE (warstwa 1) + C), zegar 240 MHz, wagi w flash, 200 cyfr
  trafnych: 193/200   zgodnych z NumPy co do bitu: 200/200
  takty na cyfrę: min 5694, mediana 6131, max 9059   (2.59 taktu na MAC, 2368 MAC)
  w tym warstwa 1 (ESP-NN, 2048 MAC): mediana 1727 taktów = 0.84 taktu na MAC; warstwa 2 w C: ok. 4404 taktów
  czas liczenia (esp_timer): mediana 28.0 µs, czyli 35714 cyfr/s, gdyby piksele były już w pamięci
  odpowiedź przez USB (laptop → płytka → laptop): min 2.50 ms, mediana 3.30 ms, max 4.73 ms
  z tego liczenie: 0.8 %

TABLICA;ESP32-S3;ESP32-S3 240 MHz, int8, ESP-NN zoptymalizowany PIE (warstwa 1) + C, wagi w flash, gniazdo USB (natywne);1;3296;303;?;?;cyfry_lab5.py, 200 cyfr, mediana; liczenie 28,0 µs (esp_timer), 6131 taktów (licznik taktów); przepustowość = 1/opóźnienie przez USB
(moc: „?”; zmierz ją w trybie `moc`, wtedy linia TABLICA ma moc Z)
```

## C1. Trzy zegary (`zegary --wariant n`)

| zegar | takty (mediana) | µs (mediana) | cyfr/s | przez USB (ms) |
|---|---|---|---|---|
| 80 | 5645 | 78.0 | 12821 | 7.48 |
| 160 | 5977 | 41.0 | 24390 | 4.68 |
| 240 | 6567 | 31.0 | 32258 | 3.61 |


## C2. Przewidywanie energii (wypełnione PRZED `moc`; godzina zapisu: 19:28)

Najtańsza cyfra, cała płytka: 240 MHz, bo czas obliczeń jest 3× krótszy niż przy 80 MHz, a całkowity prąd płytki spada ok. 2-krotnie. Najtańsza cyfra ponad bezczynność: 240 MHz, bo przy 3× krótszym czasie dostajemy niemal identyczną energię dynamiczną.Stosunek energii „cała płytka” / „ponad bezczynność” przy 240 MHz: ok. 2,4×.

## C3. Pomiar mocy (`moc --wariant n --mhz 240` i `--mhz 80`)

| | 240 MHz | 80 MHz |
|---|---|---|
| pętla ciągła: V, mA, W | 5,10 V, 74,0 mA, 0,377 W | 5,11 V, 44,0 mA, 0,225 W |
| bezczynność: V, mA, W | 5,11 V, 45,0 mA, 0,230 W | 5,11 V, 34,5 mA, 0,176 W |
| pętla zajętości: V, mA, W | 5,10 V, 64,0 mA, 0,326 W | 5,11 V, 42,0 mA, 0,214 W |
| cyfr/s w pętli | 40266 | 13827 |
| energia na cyfrę, cała płytka [µJ] | 9,4 | 16,3 |
| energia na cyfrę ponad bezczynność [µJ] | 3,7 | 3,5 |

Wydruki `moc` (oba zegary), w całości:

```
(swo-venv) PS C:\Users\huber\sprzetowe_wspomaganie\lab5> python cyfry_lab5.py moc --wariant n --mhz 240
Płytka odpowiada na porcie COM10
I lab5 1.3 idf=v5.5.6 chip=ESP32-S3 rev=0.2 rdzenie=2 zegar_mhz=240 wariant=n wagi=flash przerwania=wl gpio=4 flash_MB=2 esp_nn=zoptymalizowany tick_hz=100 usb=tak

Wariant n (int8, ESP-NN zoptymalizowany PIE (warstwa 1) + C), zegar 240 MHz.
Najpierw 200 cyfr przez USB (sprawdzenie zgodności, opóźnienie do linii TABLICA)…

Wariant n (int8, ESP-NN zoptymalizowany PIE (warstwa 1) + C), zegar 240 MHz, wagi w flash, 200 cyfr
  trafnych: 193/200   zgodnych z NumPy co do bitu: 200/200
  takty na cyfrę: min 5694, mediana 6131, max 20929   (2.59 taktu na MAC, 2368 MAC)
  w tym warstwa 1 (ESP-NN, 2048 MAC): mediana 1727 taktów = 0.84 taktu na MAC; warstwa 2 w C: ok. 4404 taktów
  czas liczenia (esp_timer): mediana 28.0 µs, czyli 35714 cyfr/s, gdyby piksele były już w pamięci
  odpowiedź przez USB (laptop → płytka → laptop): min 3.02 ms, mediana 3.69 ms, max 7.63 ms
  z tego liczenie: 0.8 %

W każdym z trzech stanów: poczekaj kilka sekund, aż odczyt miernika się ustali, i ZAPISZ na kartce napięcie [V] i prąd [mA]. Skrypt zapyta o nie dopiero po zakończeniu stanu (płytka w tym czasie nie słucha).

=== 1/3: PĘTLA CIĄGŁA przez 20 s: płytka liczy cyfrę za cyfrą bez przerwy. ===
Enter, żeby wystartować pętlę… 
  … 5 s
  … 10 s
  … 15 s
Pętla: 805313 cyfr w 20.00 s = 40266 cyfr/s (24.8 µs na cyfrę; takty min 5203, max 6890)
  napięcie w trakcie pętli [V] (Enter = brak miernika): 5.1
  prąd w trakcie pętli [mA]: 74

=== 2/3: BEZCZYNNOŚĆ przez 20 s: rdzeń śpi i czeka na przerwanie (vTaskDelay). ===
Enter… 
  … 5 s
  … 10 s
  … 15 s
  napięcie w bezczynności [V] (Enter = pomiń): 5.1062
  prąd w bezczynności [mA]: 45

=== 3/3: PĘTLA ZAJĘTOŚCI przez 20 s: procesor „czeka”, ale nie śpi (kręci pustą pętlę). ===
Enter… 
  … 5 s
  … 10 s
  … 15 s
  napięcie w pętli zajętości [V] (Enter = pomiń): 5.095
  prąd w pętli zajętości [mA]: 64

--- Wynik ---
Moc płytki w pętli ciągłej: 0.377 W   (5.10 V × 74.0 mA)
  (miernik USB mierzy na wejściu 5 V, przed stabilizatorem 3,3 V: to moc całej płytki razem ze stratą w stabilizatorze; prąd jest prawie ten sam co po stronie 3,3 V)
Energia na jedną cyfrę, cała płytka: 0.377 W / 40266 cyfr/s = 9.4 µJ   → 106692 cyfr na dżul
Moc płytki w bezczynności (rdzeń śpi): 0.230 W
Energia na cyfrę ponad bezczynność: (0.377 − 0.230) W / 40266 = 3.7 µJ
Gdyby płytka rozpoznawała jedną cyfrę na sekundę: liczenie 3.7 µJ, czekanie 230 mJ na sekundę, czyli liczenie to 0.0016 % energii.
Moc płytki w pętli zajętości (czeka, nie śpi): 0.326 W

TABLICA;ESP32-S3;ESP32-S3 240 MHz, int8, ESP-NN zoptymalizowany PIE (warstwa 1) + C, wagi w flash, gniazdo USB (natywne);1;3689;40266;0,377;Z;cyfry_lab5.py, 200 cyfr, mediana; liczenie 28,0 µs (esp_timer), 6131 taktów (licznik taktów); przepustowość z pętli ciągłej na płytce (cyfry z pamięci); moc z miernika USB w pętli ciągłej 20 s

(swo-venv) PS C:\Users\huber\sprzetowe_wspomaganie\lab5> python cyfry_lab5.py moc --wariant n --mhz 80 
Płytka odpowiada na porcie COM10
I lab5 1.3 idf=v5.5.6 chip=ESP32-S3 rev=0.2 rdzenie=2 zegar_mhz=80 wariant=n wagi=flash przerwania=wl gpio=4 flash_MB=2 esp_nn=zoptymalizowany tick_hz=100 usb=tak

Wariant n (int8, ESP-NN zoptymalizowany PIE (warstwa 1) + C), zegar 80 MHz.
Najpierw 200 cyfr przez USB (sprawdzenie zgodności, opóźnienie do linii TABLICA)…

Wariant n (int8, ESP-NN zoptymalizowany PIE (warstwa 1) + C), zegar 80 MHz, wagi w flash, 200 cyfr
  trafnych: 193/200   zgodnych z NumPy co do bitu: 200/200
  takty na cyfrę: min 5367, mediana 5509, max 6649   (2.33 taktu na MAC, 2368 MAC)
  w tym warstwa 1 (ESP-NN, 2048 MAC): mediana 1727 taktów = 0.84 taktu na MAC; warstwa 2 w C: ok. 3782 taktów
  czas liczenia (esp_timer): mediana 72.0 µs, czyli 13889 cyfr/s, gdyby piksele były już w pamięci
  odpowiedź przez USB (laptop → płytka → laptop): min 6.74 ms, mediana 7.53 ms, max 10.48 ms
  z tego liczenie: 1.0 %

W każdym z trzech stanów: poczekaj kilka sekund, aż odczyt miernika się ustali, i ZAPISZ na kartce napięcie [V] i prąd [mA]. Skrypt zapyta o nie dopiero po zakończeniu stanu (płytka w tym czasie nie słucha).

=== 1/3: PĘTLA CIĄGŁA przez 20 s: płytka liczy cyfrę za cyfrą bez przerwy. ===
Enter, żeby wystartować pętlę… 
  … 5 s
  … 10 s
  … 15 s
Pętla: 276532 cyfr w 20.00 s = 13827 cyfr/s (72.3 µs na cyfrę; takty min 5203, max 6692)
  napięcie w trakcie pętli [V] (Enter = brak miernika): 5.107
  prąd w trakcie pętli [mA]: 44

=== 2/3: BEZCZYNNOŚĆ przez 20 s: rdzeń śpi i czeka na przerwanie (vTaskDelay). ===
Enter… 
  … 5 s
  … 10 s
  … 15 s
  napięcie w bezczynności [V] (Enter = pomiń): 5.112
  prąd w bezczynności [mA]: 34.5

=== 3/3: PĘTLA ZAJĘTOŚCI przez 20 s: procesor „czeka”, ale nie śpi (kręci pustą pętlę). ===
Enter… 
  … 5 s
  … 10 s
  … 15 s
  napięcie w pętli zajętości [V] (Enter = pomiń): 5.107
  prąd w pętli zajętości [mA]: 42

--- Wynik ---
Moc płytki w pętli ciągłej: 0.225 W   (5.11 V × 44.0 mA)
  (miernik USB mierzy na wejściu 5 V, przed stabilizatorem 3,3 V: to moc całej płytki razem ze stratą w stabilizatorze; prąd jest prawie ten sam co po stronie 3,3 V)
Energia na jedną cyfrę, cała płytka: 0.225 W / 13827 cyfr/s = 16.3 µJ   → 61531 cyfr na dżul
Moc płytki w bezczynności (rdzeń śpi): 0.176 W
Energia na cyfrę ponad bezczynność: (0.225 − 0.176) W / 13827 = 3.5 µJ
Gdyby płytka rozpoznawała jedną cyfrę na sekundę: liczenie 3.5 µJ, czekanie 176 mJ na sekundę, czyli liczenie to 0.0020 % energii.
Moc płytki w pętli zajętości (czeka, nie śpi): 0.214 W

TABLICA;ESP32-S3;ESP32-S3 80 MHz, int8, ESP-NN zoptymalizowany PIE (warstwa 1) + C, wagi w flash, gniazdo USB (natywne);1;7526;13827;0,225;Z;cyfry_lab5.py, 200 cyfr, mediana; liczenie 72,0 µs (esp_timer), 5509 taktów (licznik taktów); przepustowość z pętli ciągłej na płytce (cyfry z pamięci); moc z miernika USB w pętli ciągłej 20 s

```

Linia `TABLICA` wpisana do arkusza (240 MHz): 

```
TABLICA;ESP32-S3;ESP32-S3 240 MHz, int8, ESP-NN zoptymalizowany PIE (warstwa 1) + C, wagi w flash, gniazdo USB (natywne);1;3689;40266;0,377;Z;cyfry_lab5.py, 200 cyfr, mediana; liczenie 28,0 µs (esp_timer), 6131 taktów (licznik taktów); przepustowość z pętli ciągłej na płytce (cyfry z pamięci); moc z miernika USB w pętli ciągłej 20 s
```

## D. PPK2 (stanowisko)

Wariant ___, zegar ___ MHz: czas impulsu ___ µs, średni prąd w impulsie ___ mA przy ___ V, prąd przed impulsem ___ mA, energia jednej inferencji ___ µJ (ponad bezczynność: ___ µJ). Porównanie z C3: ___.

## Odpowiedzi na pytania ❓ 1–11

1. 
2. 
3. 
4. PS C:\Users\huber\sprzetowe_wspomaganie\lab5> python cyfry_lab5.py test --wariant n --przerwania 1
Płytka odpowiada na porcie COM10
I lab5 1.3 idf=v5.5.6 chip=ESP32-S3 rev=0.2 rdzenie=2 zegar_mhz=240 wariant=n wagi=flash przerwania=wyl gpio=4 flash_MB=2 esp_nn=zoptymalizowany tick_hz=100 usb=tak
  50/200 cyfr…
  100/200 cyfr…
  150/200 cyfr…
  200/200 cyfr…

Wariant n (int8, ESP-NN zoptymalizowany PIE (warstwa 1) + C), zegar 240 MHz, wagi w flash, 200 cyfr
  trafnych: 193/200   zgodnych z NumPy co do bitu: 200/200
  takty na cyfrę: min 5693, mediana 6132, max 9559   (2.59 taktu na MAC, 2368 MAC)
  w tym warstwa 1 (ESP-NN, 2048 MAC): mediana 1727 taktów = 0.84 taktu na MAC; warstwa 2 w C: ok. 4405 taktów
  czas liczenia (esp_timer): mediana 29.0 µs, czyli 34483 cyfr/s, gdyby piksele były już w pamięci
  odpowiedź przez USB (laptop → płytka → laptop): min 2.49 ms, mediana 2.96 ms, max 5.81 ms
  z tego liczenie: 1.0 %

TABLICA;ESP32-S3;ESP32-S3 240 MHz, int8, ESP-NN zoptymalizowany PIE (warstwa 1) + C, wagi w flash, gniazdo USB (natywne);1;2956;338;?;?;cyfry_lab5.py, 200 cyfr, mediana; liczenie 29,0 µs (esp_timer), 6132 taktów (licznik taktów); przepustowość = 1/opóźnienie przez USB
(moc: „?”; zmierz ją w trybie `moc`, wtedy linia TABLICA ma moc Z)

5.
6.
7.
8.
9.
10.
11.

## Zadania dodatkowe (jeśli robione)

## Uwagi: co nie zadziałało, ile minut zajęła każda część, co było niejasne w instrukcji
