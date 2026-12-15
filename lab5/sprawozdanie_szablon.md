# Lab 5: sprawozdanie

**Zespół (inicjały jak w tablicy wyników):** HW+MP · **Grupa:** 2· **Data zajęć:** 15.12.2026
**Laptop:** system operacyjny ___, Python ___ · **Płytka nr:** 1 · **Gniazdo:** __USB__ / ~~UART~~ · **Port:** COM11
**Miernik USB:** __własny pomiar__ / ~~odczyt od zespołu ___~~ (wariant ___, zegar ___ MHz)
tu powyżej coś zmienić bo nowy port

COM10          odpowiada (2 ms): I lab5 1.3 idf=v5.5.6 chip=ESP32-S3 rev=0.2 rdzenie=2 zegar_mhz=240 wariant=i wagi=flash przerwania=wl gpio=4 flash_MB=2 esp_nn=zoptymalizowany tick_hz=100 usb=tak
Płytka odpowiada na porcie COM10
I lab5 1.3 idf=v5.5.6 chip=ESP32-S3 rev=0.2 rdzenie=2 zegar_mhz=240 wariant=i wagi=flash przerwania=wl gpio=4 flash_MB=2 esp_nn=zoptymalizowany tick_hz=100 usb=tak

## A2. Przewidywanie (wypełnione PRZED `warianty`; godzina zapisu: 19:00)

| Wariant | Taktów na MAC (założenie) | Taktów na cyfrę (rachunek) | Czas przy 240 MHz |
|---|---|---|---|
| `i` int8 w C | 4 | 9 472 | 39,5 µs|
| `f` float32 |4 | 9 472 | 39,5 µs|
| `n` ESP-NN: warstwa 1 0,45 taktu/MAC × 2 048 + warstwa 2 jak `i` | 0,93| 0,45 * 2048 + 4 * 320 = 2 202| 9,2 µs|

dla i: zakres 3-6 taktów/MAC - przyjmuje 4.
dla f: przewidujemy taką sam czas odpowiedzi co dla i
Przewidywane przyspieszenie `n` względem `i` (Amdahl): 4,3×. Przewidywany czas odpowiedzi przez USB na jedną cyfrę: 3 ms (gniazdo USB).

## B. Cztery warianty (`python cyfry_lab5.py warianty`, 240 MHz, 50 cyfr)

| w | trafne | zgodne z NumPy | takty (mediana) | taktów na MAC | µs |
|---|---|---|---|---|---|
| f | | | | | |
| i | | | | | |
| a | | | | | |
| n | | | | | |

Płytka odpowiada na porcie COM10
Zegar 240 MHz, wagi w flash, 50 cyfr na wariant
w   opis                                               trafne    zgodne       takty      takt/MAC  µs        
f   float32, pętle w C                                 50/50     50/50        14001      5.91      60.5      
i   int8, pętle w C                                    50/50     50/50        17706      7.48      75.0      
a   int8, ESP-NN ANSI C (warstwa 1) + C                50/50     50/50        26838      11.33     114.0     
n   int8, ESP-NN zoptymalizowany PIE (warstwa 1) + C   50/50     50/50        5887       2.49      27.0 
TO ŁADNIEJ W TĄ TABELKE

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


do pytania 4:
PS C:\Users\huber\sprzetowe_wspomaganie\lab5> python cyfry_lab5.py test --wariant n --przerwania 1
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


## C1. Trzy zegary (`zegary --wariant n`)

| zegar | takty (mediana) | µs (mediana) | cyfr/s | przez USB (ms) |
|---|---|---|---|---|
| 80 | | | | |
| 160 | | | | |
| 240 | | | | |

Płytka odpowiada na porcie COM10
Wariant n (int8, ESP-NN zoptymalizowany PIE (warstwa 1) + C), 50 cyfr na zegar
zegar    takty (mediana)  µs (mediana)   cyfr/s       przez USB (ms)
80       5645             78.0           12821        7.48          
160      5977             41.0           24390        4.68          
240      6567             31.0           32258        3.61          

Takty na cyfrę nie zależą od zegara (ta sama praca), czas = takty / zegar. Moc zmierz osobno dla każdego zegara w trybie `moc --mhz …`.


## C2. Przewidywanie energii (wypełnione PRZED `moc`; godzina zapisu: 19:28)

Najtańsza cyfra, cała płytka: 240 MHz, bo czas obliczeń jest 3× krótszy niż przy 80 MHz, a całkowity prąd płytki spada ok. 2-krotnie. Najtańsza cyfra ponad bezczynność: 240 MHz, bo przy 3× krótszym czasie dostajemy niemal identyczną energię dynamiczną.Stosunek energii „cała płytka” / „ponad bezczynność” przy 240 MHz: ok. 2,4×.

## C3. Pomiar mocy (`moc --wariant n --mhz 240` i `--mhz 80`)

| | 240 MHz | 80 MHz |
|---|---|---|
| pętla ciągła: V, mA, W | | |
| bezczynność: V, mA, W | | |
| pętla zajętości: V, mA, W | | |
| cyfr/s w pętli | | |
| energia na cyfrę, cała płytka [µJ] | | |
| energia na cyfrę ponad bezczynność [µJ] | | |

Wydruki `moc` (oba zegary), w całości:

```
(wklej)
```

Linia `TABLICA` wpisana do arkusza (240 MHz): 

```
(wklej)
```

## D. PPK2 (stanowisko)

Wariant ___, zegar ___ MHz: czas impulsu ___ µs, średni prąd w impulsie ___ mA przy ___ V, prąd przed impulsem ___ mA, energia jednej inferencji ___ µJ (ponad bezczynność: ___ µJ). Porównanie z C3: ___.

## Odpowiedzi na pytania ❓ 1–11

1.
2.
3.
4.
5.
6.
7.
8.
9.
10.
11.

## Zadania dodatkowe (jeśli robione)

## Uwagi: co nie zadziałało, ile minut zajęła każda część, co było niejasne w instrukcji
