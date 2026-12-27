# Lab 5: sprawozdanie

**Zespół (inicjały jak w tablicy wyników):** HW+MP · **Grupa:** 2· **Data zajęć:** 15.12.2026
**Laptop:** system operacyjny Windows, Python 3.9.13 · **Płytka nr:** 1 · **Gniazdo:** __USB__ / ~~UART~~ · **Port:** COM10
**Miernik USB:** __własny pomiar__ / ~~odczyt od zespołu ___~~ (wariant n, zegar 240 MHz)


## A2. Przewidywanie (wypełnione PRZED `warianty`; godzina zapisu: 19:00)

| Wariant | Taktów na MAC (założenie) | Taktów na cyfrę (rachunek) | Czas przy 240 MHz |
|---|---|---|---|
| `i` int8 w C | 4 | 9 472 | 39,5 µs|
| `f` float32 |4 | 9 472 | 39,5 µs|
| `n` ESP-NN: warstwa 1 0,45 taktu/MAC x 2 048 + warstwa 2 jak `i` | 0,93| 0,45 * 2048 + 4 * 320 = 2 202| 9,2 µs|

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

Najtańsza cyfra, cała płytka: 240 MHz, bo czas obliczeń jest 3x krótszy niż przy 80 MHz, a całkowity prąd płytki spada ok. 2-krotnie. Najtańsza cyfra ponad bezczynność: 240 MHz, bo przy 3x krótszym czasie dostajemy niemal identyczną energię dynamiczną.Stosunek energii „cała płytka” / „ponad bezczynność” przy 240 MHz: ok. 2,4x.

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

1. Wszystkie warianty wyszły wolniejsze, niż zakładałiśmy. Dla wariantu i przewidzieliśmyh 4 takty/MAC, a wyszło 7,48 czyli niemal 2 razy wolniej, a dla f wyszedł wynik 5,91 (prawie 1,5x wolniej niż zakładane 4). Wariantu a nie było w przewidywaniach i wyszedł najgorzej, bo 11,33 taktu/MAC. Dla n założyliśmy 0,93 taktu/MAC, a wyszło 2,49 na 50 cyfrach i 2,59 na 200 cyfrach (ponad 2,5x wolniej). W porównaniu z poprzednimi labami pętle w Pythonie (140–260 taktów/MAC) są ponad 20x wolniejsze od C na ESP32-S3, a numpy (3–4 MAC/takt) i FPGA z 8 DSP (ok. 0,16 taktu/MAC) są znacznie szybsze. Najbliżej mikrokontrolera z pętlą w C (5,91–11,33 taktu/MAC) jest nasz cpp ikj_O0 z lab 1 (11–15 taktów/MAC przy 3–4 GHz), a samej warstwie 1 w ESP-NN (0,84) do FPGA z 1 blokiem DSP z lab 4 (ok. 1,05 taktu/MAC).
2. Z wydruku test --wariant n wynika, że warstwa 1 w ESP-NN zajmuje 1 727 taktów, a warstwa 2 w C ok. 4 404 takty (łącznie 6 131 taktów). W wariancie a sama warstwa 1 zajmuje 22 434 takty (83,6 % czasu), więc asembler przyspiesza ją około 13-krotnie (22 434 / 1 727), ale całą sieć już tylko 4,38x względem testu na 200 cyfrach (26 838 / 6 131) albo 4,56x na 50 cyfrach z warianty (26 838 / 5 887). Z prawa Amdahla, gdyby przenieść także warstwę 2 (320 MAC) do ESP-NN przy tym samym tempie 0,84 taktu/MAC, zeszłaby ona do ok. 269 taktów, a cała sieć do ok. 1 996 taktów, co dałoby przyspieszenie ok. 13,4x względem a i ok. 3,1x względem obecnego n. Z kolei nieskończenie szybki asembler tylko w warstwie 1 (0 taktów, zostają 4 404 takty warstwy 2, czyli 16,4 % czasu a) dałby względem a maksymalnie 1 / 0,164 czyli około 6,1x przyspieszenia.
3. Arytmetyka całkowita jest dokładna i łączna, więc kolejność sumowania w C, asemblerze, numpy czy na FPGA nie zmienia wyniku co do bitu (różnica względem lab 4 wynika tylko z zaokrąglania zamiast obcinania). Natomiast float nie jest łączny, bo zaokrągla po każdym działaniu, więć inna kolejność sumowania w pętli f niż w wektorowym numpy daje drobne różnice (to samo zjawisko co przy -ffast-math z lab 1).
4. Rozrzut dokładają system operacyjny, sterownik i pamięć podręczna dlatego zgodnie z W5 układ czasu rzeczywistego projektuje się pod najgorszy przypadek (max), a nie pod medianę. Po wyłączeniu przerwań (--przerwania 1) min i mediana praktycznie się nie zmieniły (5694->5693 i 6131->6132), a max nadal sięgnął 9559 zamiast 9059 (nie było już ekstremalnych pików jak 20 929 w biegu moc), co pokazuje, że ok. 3,4 tysiąca taktów rozrzutu wynika głównie z cache Flasha. W układzie FPGA z lab 4 nie było żadnego rozrzutu taktów, bo każda cyfra zajmowała dokładnie 380 taktów, bo nie było tam systemu operacyjnego, sterownika ani pamięci podręcznej.
5. Liczenie (28 µs) to tylko 0,8% odpowiedzi przez USB, czyli między wynikami z lab 4. Wąskim gardłem stałoby się dopiero przy lokalnym pobieraniu danych np. z kamery lub przesyłaniu ich wsadami.
6. Czas odpowiedzi przez USB wzrósł 2,07x (z 3,61 ms przy 240 MHz do 7,48 ms przy 80 MHz), zamiast x3. Samo liczenie wydłużyło się tylko o 47 µs (z 31 do 78 µs; 2,52x, bo przy 80 MHz spadła liczba taktów z 6567 do 5645 przez mniej czekania na Flasha), więc nie ono odpowiada za skok o 3,87 ms. Ten wzrost bierze się głównie z pozostałego kodu na ESP32-S3 (obsługa USB i system), który też zwalnia z zegarem, ale całość nie rośnie 3x, bo stałą część stanowi opóźnienie samej transmisji USB, sterownika i komputera.
7. Moc spadła z 0,377W dla 240MHz do 0,225W dla 80 MHz, czyli 1,68x zamiast zakładanych 2x, bo stałą część pobiera płytka w bezczynności (0,230 W i 0,176 W). Zgodnie z przewidywaniem dla całej płytki najtańsze było 240 MHz (9,4 wobec 16,3 µJ), a stosunek całej płytki do nadwyżki wyszedł 2,54x zamiast 2,4x. Niezghodnie z przewidywaniami wyszło przy energii ponad bezczynność gdzie zakładaliśmy wygraną 240MHz, a wyszedł niemal remis z lekką przewagą 80MHz (3,5 vs 3,7 µJ), bo nadwyżka mocy spadła równo 3x, a tempo liczenia tylko 2,91x.
8. Przy 240 MHz na samo liczenie idzie 3,7 µJ, a na bycie włączonym 5,7 µJ, a przy 80 MHz odpowiednio 3,5 µJ i 12,8 µJ. Przy jednej cyfrze na sekundę liczenie to zaledwie 0,0016 % energii doby przy 240 MHz i 0,0020 % przy 80 MHz. Jeśli układ tylko czeka w waiti, zużyje mnije przy 80 MHz. Dla urządzenia bateryjnego oznacza to, że między cyframi musi wchodzić w głębokie uśpienie, a wybudzać się na 240 MHz, szybko policzyć i od razu wrócić do snu.
9. Pętla zajętości pobiera przy 240 MHz o 19 mA więcej niż bezczynność i tylko 10 mA mniej niż ciągłe liczenie, a przy 80 MHz o 7,5 mA więcej. W pustej pętli rdzeń pozostaje w pełni taktowany i cały czas wykonuje instrukcje skoku, więc marnuje niemal tyle samo energii co podczas faktycznych obliczeń. Dlatego kaskada z W5 oszczędza energię tylko wtedy, gdy drugi etap faktycznie śpi albo ma odcięte zasilanie między wybudzeniami. Jeśli zamiast tego czekałby w pętli odpytującej flagę, pobierałby prawie pełną moc niezależnie od tego, jak rzadko uruchamia się główny model.
10.  FPGA zużywa 6,34 µJ/cyfrę (0,2W x 31,7µs), więc przy wsadzie 1 wygrywa efektywnością z ESP32-S3 (9,4 µJ na 240 MHz, 16,3 µJ na 80 MHz). GPU (70 W) i laptop (15–45 W, ok. 1–3 µJ) wypadają bardzo słabo przy wsadzie 1 przez narzut i bezczynność, ale wygrywają na dżul przy dużym wsadzie. Kolejność zależy od metody: dla całego urządzenia rządzi niski pobór spoczynkowy (FPGA, potem ESP32 240 MHz), a po odjęciu bezczynności zyskują mocniejsze układy.
11. 

## Zadania dodatkowe (jeśli robione)

## Uwagi: co nie zadziałało, ile minut zajęła każda część, co było niejasne w instrukcji
