# Lab 5: sprawozdanie

**Zespół (inicjały jak w tablicy wyników):** HW+MP · **Grupa:** 2· **Data zajęć:** 15.12.2026
**Laptop:** system operacyjny ___, Python ___ · **Płytka nr:** ___ · **Gniazdo:** USB / UART · **Port:** ___
**Miernik USB:** własny pomiar / odczyt od zespołu ___ (wariant ___, zegar ___ MHz)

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

Wydruk `python cyfry_lab5.py test --wariant n` (200 cyfr), w całości:

```
(wklej)
```

## C1. Trzy zegary (`zegary --wariant n`)

| zegar | takty (mediana) | µs (mediana) | cyfr/s | przez USB (ms) |
|---|---|---|---|---|
| 80 | | | | |
| 160 | | | | |
| 240 | | | | |

## C2. Przewidywanie energii (wypełnione PRZED `moc`; godzina zapisu: ___)

Najtańsza cyfra, cała płytka: ___ MHz, bo ___. Najtańsza cyfra ponad bezczynność: ___ MHz, bo ___.
Stosunek energii „cała płytka” / „ponad bezczynność” przy 240 MHz: ok. ___×.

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
