# Lab 5 — ta sama sieć za 25 zł: mikrokontroler ESP32-S3 i energia

**Sprzętowe wspomaganie obliczeń AI** · 90 minut · zespoły jak dotąd · własny laptop ze zwykłym Pythonem z części A instalacji (`numpy`, `pyserial`) · płytka ESP32-S3 z gotowym oprogramowaniem (niczego nie instalujesz ani nie wgrywasz) · miernik USB albo odczyt z zespołu, który go ma

## O co chodzi

Ta sama sieć od cyfr (64 → 32 → 10, wagi z lab 1) przeszła już przez Twój procesor (lab 1), kartę graficzną (lab 2) i układ FPGA (lab 4). Dziś liczy ją **mikrokontroler** ESP32-S3: procesor za kilkanaście złotych, z 512 kB pamięci, bez systemu operacyjnego takiego jak na laptopie, zasilany z gniazda USB. Oprogramowanie na płytce jest gotowe (ESP-IDF, źródła w paczce) i ma w sobie cztery wersje tej samej sieci:

| Wariant | Co liczy | Skąd się bierze szybkość |
|---|---|---|
| `f` | float32, zwykłe pętle w C | jednostka zmiennoprzecinkowa rdzenia (FPU) |
| `i` | int8, zwykłe pętle w C: **arytmetyka Twojego układu z lab 4**, z jedną zmianą: aktywacja zaokrąglana zamiast obcinanej | tylko kompilator |
| `a` | int8, warstwa 1 przez bibliotekę ESP-NN w wersji „ANSI C” (jej kod referencyjny: zwykłe, przenośne C, bez asemblera), warstwa 2 w C | jak `i`, kod napisany przez Espressif |
| `n` | int8, warstwa 1 przez ESP-NN **zoptymalizowaną** (asembler z instrukcjami wektorowymi PIE: 16 mnożeń i dodawań w jednej instrukcji), warstwa 2 w C | SIMD, jak AVX w lab 1 |

Twój laptop wysyła płytce piksele przez USB, płytka odsyła 10 wyników, cyfrę i **liczbę taktów zegara** zużytych na liczenie (licznik w rdzeniu, jak licznik taktów w uprzęży z lab 4). Do tego mierzymy **energię**: moc z miernika USB wpiętego między laptop a płytkę, razy czas. Wychodzi wiersz ESP32-S3 do tablicy wyników: pierwszy w tym kursie z mocą **zmierzoną**, a nie oszacowaną.

Pytanie zajęć: **ile kosztuje jedno rozpoznanie w mikrodżulach, i od czego ten koszt zależy** (kompilator, instrukcje wektorowe, zegar, czekanie)?

- **Część A (podłączenie i przewidywanie):** płytka odpowiada; zanim cokolwiek zmierzysz, zapisujesz, ile taktów na cyfrę spodziewasz się dla każdego wariantu.
- **Część B (cztery warianty):** takty na cyfrę, takty na MAC, zgodność z NumPy co do bitu; wiersz do tablicy.
- **Część C (zegar i energia):** 80, 160 i 240 MHz; moc w pętli ciągłej, w bezczynności i w pustej pętli; energia na cyfrę. Przewidywanie: przy którym zegarze jedna cyfra kosztuje najmniej dżuli?
- **Część D (stanowisko):** Power Profiler Kit II pokazuje prąd 100 000 razy na sekundę: widać pojedynczą inferencję jako impuls i jej energię z pola pod wykresem. Porównanie z Twoim rachunkiem z miernika USB.

Po zajęciach będziesz umieć:

- zmierzyć czas jednej inferencji na mikrokontrolerze licznikiem taktów i przeliczyć go na takty na MAC, tak jak na lab 1;
- wyjaśnić, skąd bierze się różnica między pętlą w C a biblioteką z instrukcjami wektorowymi, i dlaczego przyspieszenie całej sieci jest mniejsze niż przyspieszenie jednej warstwy (Amdahl, W2);
- policzyć energię jednej inferencji z mocy i czasu, z rozróżnieniem „cała płytka” i „ponad bezczynność”, i powiedzieć, co dokładnie mierzy miernik USB, a czego nie;
- przewidzieć i sprawdzić, jak zegar procesora zmienia czas, moc i energię na wynik.

## Zanim zaczniesz

- **Zwykły Python z części A instalacji** (nie ten z OSS CAD Suite): `numpy` i `pyserial`. Sprawdź: `python -c "import numpy, serial; print('OK')"` (Linux/macOS: `python3`). Jeśli brakuje: `python -m pip install pyserial`.
- Pliki rozpakowane do katalogu o krótkiej ścieżce bez spacji (np. `C:\swo\lab5`).
- **Kabel USB-C z liniami danych** (nie tylko do ładowania). Płytka ma **dwa gniazda USB-C**; oba ją zasilają i na obu odpowiada to samo oprogramowanie. Płytkę kładziesz metalową puszką modułu z napisem ESPRESSIF do góry, gniazda na dole. **Używaj lewego**: to natywny port USB układu ESP32-S3; Windows 10/11, macOS i Linux obsługują go bez instalowania sterownika (na Windows: „Urządzenie szeregowe USB”). Prawe gniazdo prowadzi przez mały układ mostka USB-UART (CH343) do zwykłego portu szeregowego układu; to wyjście awaryjne, gdyby lewe nie działało (na Windows mostek może wymagać sterownika WCH CH343SER, prowadzący ma go na pendrivie). **Pomiar mocy w części C robisz na lewym gnieździe**, tak jak wszyscy, żeby moce różnych zespołów dało się porównać.
- **Miernik USB** (pięć na grupę, oznaczone M1–M5; czasem chwila czekania): wpinasz go między laptop a kabel płytki; pokazuje napięcie [V] i prąd [mA]. Tanie mierniki różnią się między sobą o kilka mA, dlatego **wszystkie stany i oba zegary mierzysz tym samym miernikiem** i zapisujesz jego numer. Jeśli Twój laptop ma tylko USB-C, potrzebna jest przejściówka USB-C → USB-A przed miernikiem. Bez miernika też zrobisz całe zajęcia: moc bierzesz z odczytu zespołu, który go miał, dla tego samego wariantu i zegara, i zaznaczasz to w sprawozdaniu.
- **W5 i W6 przeczytane**, przynajmniej slajdy „Procesor sygnałowy” (W5) i blok o mikrokontrolerze z instrukcjami wektorowymi (W6). Słownik pojęć jest na końcu tego pliku.
- **Nie wgrywasz niczego na płytkę** i nie wciskasz przycisków BOOT/RESET (RESET nie szkodzi, BOOT przy włączaniu wprowadza płytkę w tryb programowania: wtedy milczy; odłącz i podłącz kabel).

## Pliki

| Plik | Rola |
|---|---|
| `cyfry_lab5.py` | rozmowa z płytką: `port`, `info`, `test`, `warianty`, `zegary`, `moc` |
| `model_lab5.py` | model referencyjny NumPy (float32 i int8), ten sam co w układzie; skrypt porównuje z nim wyniki płytki |
| `dane/wagi_cyfry.npz` | wagi z lab 1 i 200 cyfr testowych (ten sam plik co na lab 1 i lab 4) |
| `dane/wzorzec_lab5.txt` | 10 wyników int8 i float dla każdej cyfry testowej (do wglądu) |
| `firmware/` | źródła oprogramowania płytki (ESP-IDF v5.5.6): `main/siec.c` to cztery warianty sieci, `main/main.c` konsola i pomiar, `components/esp-nn` biblioteka Espressif. Do czytania; budowanie tylko w zadaniu dodatkowym i w mini-projektach D (instrukcja instalacji, część C) |
| `sprawozdanie_szablon.md` | to, co oddajesz |

## Jak pracujemy (te same trzy zasady co na lab 3 i 4)

1. **Przewidywanie przed pomiarem.** Liczbę zapisujesz w sprawozdaniu, zanim uruchomisz pomiar.
2. **Takty i licznik zamiast stopera** tam, gdzie się da: czas liczenia = takty / zegar. Stoper (czas odpowiedzi przez USB) mierzy to, czego licznik nie widzi: port, USB, system Twojego laptopa.
3. **Liczba bez opisu jest bezwartościowa.** Każda moc ma oznaczenie **Z** (zmierzona) albo **O** (oszacowana) i opis, co było w zmierzonym czasie (wariant, zegar, czy rdzeń spał).

---

## Część A: podłączenie i przewidywanie (ok. 12 min)

### A1. Płytka odpowiada (3 min)

Podłącz płytkę kablem do laptopa (na razie bez miernika). Na płytce może zaświecić dioda zasilania; nic więcej nie powinno się dziać. W zwykłym oknie Pythona, w katalogu z plikami:

```
python cyfry_lab5.py port
python cyfry_lab5.py info
```

`port` wypisuje porty szeregowe i mówi, który odpowiada (`lab5 1.3 …`). Na Windows to `COMx`, na Linuksie `/dev/ttyACM0`, na macOS `/dev/cu.usbmodem…`. Jeśli podłączysz oba gniazda naraz, zobaczysz dwa porty i oba odpowiedzą. `info` pokazuje m.in. wersję ESP-IDF, zegar (240 MHz), wybrany wariant i czy biblioteka ESP-NN jest w wersji zoptymalizowanej. Jeśli skrypt sam nie znajduje płytki, dopisuj `--port COMx` do każdego polecenia.

### A2. Przewidywanie (zapisz w sprawozdaniu, 9 min)

Sieć to 2 368 mnożeń i dodawań (MAC) na cyfrę. Rdzeń ESP32-S3 (Xtensa LX7) wykonuje w każdym takcie najwyżej jedną zwykłą instrukcję. Zapisz **przewidywaną liczbę taktów na cyfrę** dla trzech wariantów, z rachunkiem:

1. **`i` (int8, pętle w C).** Wewnętrzna pętla `acc += w[i] * x[i]` to co najmniej: odczyt wagi z pamięci, odczyt piksela, mnożenie, dodawanie, zwiększenie licznika, skok. Kompilator część z tego łączy i rozwija pętlę (lab 1), ale nie używa instrukcji wektorowych. Przyjmij 3–6 taktów na MAC i policz zakres.
2. **`f` (float32).** Jednostka zmiennoprzecinkowa ma instrukcję „pomnóż i dodaj” (`madd.s`), więc mnożenie i dodawanie to jedna instrukcja, a liczby są 4-bajtowe (odczyt bez rozszerzania znaku). Czy będzie szybciej, czy wolniej niż `i`? Zapisz zdanie i liczbę.
3. **`n` (ESP-NN zoptymalizowany).** Instrukcja `ee.vmulas.s8.accx` mnoży **16 par liczb int8 naraz** i dodaje do akumulatora. Warstwa 1 (2 048 MAC) to w ideale 128 takich instrukcji. Do tego odczyty 16-bajtowych wektorów, zaokrąglenie i nasycenie każdej z 32 aktywacji, a **warstwa 2 (320 MAC) liczy się dalej zwykłą pętlą w C** (tak jest napisane oprogramowanie; dlaczego, wyjaśnia `siec.c`). Policz: warstwa 1 przy 0,3–0,6 taktu na MAC plus warstwa 2 jak w punkcie 1. Jakiego przyspieszenia całej sieci względem `i` się spodziewasz? (W2: prawo Amdahla.)

Zapisz też przewidywany **czas odpowiedzi przez USB** na jedną cyfrę: 128 znaków hex + komenda do płytki i ok. 90 znaków odpowiedzi. Na lewym gnieździe (natywne USB) nie ma „bodów”: USB pełnej szybkości (12 Mbit/s) dzieli czas na ramki po 1 ms, a system i Python dokładają swoje. Dla porównania policz też prawe gniazdo: tam mostek rozmawia z układem zwykłym portem szeregowym 115 200 bodów, jak na lab 4 (10 bitów na znak). Zadanie dodatkowe: zmierz oba (`test --port …`).

---

## Część B: cztery warianty (ok. 20 min)

```
python cyfry_lab5.py warianty
```

Dla każdego wariantu 50 cyfr: trafność, zgodność z NumPy, mediana taktów, takty na MAC, mikrosekundy. Przepisz tabelę do sprawozdania. Potem pełne 200 cyfr dla wariantu, który pójdzie do tablicy (zoptymalizowany ESP-NN):

```
python cyfry_lab5.py test --wariant n
```

Wydruk: trafność (ma być 193/200 jak na lab 1 i lab 4), zgodność z NumPy co do bitu (200/200; dla `f` tylko ta sama cyfra, bo float sumuje w innej kolejności niż NumPy), takty min / mediana / max, czas liczenia z licznika, czas odpowiedzi przez USB i udział liczenia w tej odpowiedzi, na końcu linia `TABLICA;…` z mocą „?”. Wklej cały wydruk do sprawozdania. Dla ciekawych: `test --wariant i` i `--wariant f` (po ok. 30 s).

Pytania ❓:

1. Takty na MAC dla `i`, `f`, `a`, `n` a Twoje przewidywania: gdzie się rozminąłeś/-aś i o ile? Zestaw z lab 1 (pętle w Pythonie: 1 MAC na 140–260 taktów; NumPy przy wsadzie: 3–4 MAC na takt; Twój C++) i z FPGA z lab 4 (1 MAC na takt w jednym bloku DSP, 8 MAC na takt w ośmiu). Który wiersz tej listy jest najbliżej mikrokontrolera z pętlą w C, a który z ESP-NN?
2. `a` i `n` liczą to samo (ten sam kod biblioteki, raz w C, raz w asemblerze). Z wydruku `test --wariant n` odczytaj takty warstwy 1 i warstwy 2. O ile razy szybsza jest warstwa 1 w asemblerze niż w C (`a`), a o ile cała sieć? Policz z prawa Amdahla, ile dałoby przeniesienie także warstwy 2 do ESP-NN, i ile dałby nieskończenie szybki asembler.
3. Warianty `i`, `a` i `n` dają **co do bitu** te same wyniki co NumPy (`model_lab5.py`). Z Twoim układem z lab 4 dają te same cyfry 200/200, ale nie te same bity: tu aktywacja jest zaokrąglana (`+32` przed `>> 6`), a na lab 4 była obcinana, więc część aktywacji różni się o 1. Wariant `f` różni się od NumPy w czwartym miejscu po przecinku. Dlaczego ta sama arytmetyka całkowita daje identyczny wynik w C, w asemblerze, w NumPy i na FPGA, a zmiennoprzecinkowa nie? (Lab 4, slajd „stały przecinek”; lab 1, `-ffast-math`.)
4. Rozrzut: `max` taktów bywa wyraźnie większy niż mediana. Skąd (W5: mediana a najgorszy przypadek)? Sprawdź z `--przerwania 1` (przerwania wyłączone na czas liczenia): co się zmienia w min, medianie i max? Czy w układzie FPGA z lab 4 był jakikolwiek rozrzut taktów?
5. Czas odpowiedzi przez USB a czas liczenia: jaki procent odpowiedzi to liczenie? Porównaj z lab 4 (ok. 2 % przy 1 MAC-u, 0,3 % przy 8). Co by się musiało zmienić, żeby liczenie było wąskim gardłem?

---

## Część C: zegar i energia (ok. 30 min, w tym kolejka do miernika)

### C1. Trzy zegary (5 min, bez miernika)

```
python cyfry_lab5.py zegary --wariant n
```

80, 160 i 240 MHz, po 50 cyfr. Przepisz tabelę. Pytanie ❓ 6: takty na cyfrę są (prawie) te same przy każdym zegarze, a czas różni się 3×. Czy odpowiedź przez USB też różni się 3×? Dlaczego nie?

### C2. Przewidywanie energii (zapisz przed pomiarem, 3 min)

Energia jednej cyfry = moc × czas. Czas przy 80 MHz jest 3× dłuższy niż przy 240 MHz. Czy moc płytki przy 80 MHz będzie 3× mniejsza? Karta katalogowa ESP32-S3 (v2.2, tabela 5-9 „Modem-sleep”: sam układ, radio wyłączone, zegary peryferiów wyłączone) podaje dla 240 / 160 / 80 MHz: jeden rdzeń liczący zwykłymi instrukcjami **51 / 40 / 28 mA**; jeden rdzeń liczący instrukcjami 128-bitowymi (PIE, czyli nasz wariant `n`) **72 / 54 / 35 mA**; oba rdzenie bezczynne (`waiti`) **33 / 28 / 22 mA**. Do tego płytka: stabilizator napięcia, układ mostka USB, dioda zasilania: razem kilkanaście–kilkadziesiąt mA niezależnie od zegara, a miernik stoi przed stabilizatorem (5 V), więc pokazuje prąd przy 5 V.

Zapisz: **przy którym zegarze jedna cyfra kosztuje najmniej energii (a) licząc całą płytkę, (b) licząc tylko nadwyżkę ponad bezczynność?** I o ile razy różnią się te dwie energie przy 240 MHz?

### C3. Pomiar mocy (miernik, ok. 6 min na zespół)

Wepnij miernik między laptop a kabel płytki (kabel w lewym gnieździe). Wszystkie trzy stany i oba zegary mierz **tym samym miernikiem** i zapisz jego numer (M1–M5): każdy miernik ma inny błąd stały (przesunięcie zera, kilka mA), ale ten błąd znika w różnicy dwóch odczytów z tego samego miernika, a energia „ponad bezczynność” to właśnie różnica. Skrypt uruchamia trzy przebiegi po 20 s i po każdym pyta o odczyt:

```
python cyfry_lab5.py moc --wariant n --mhz 240
python cyfry_lab5.py moc --wariant n --mhz 80
```

Najpierw skrypt sprawdza 200 cyfr przez USB (zgodność z NumPy, opóźnienie do linii `TABLICA`). Potem trzy stany po 20 s. **W każdym stanie zapisz na kartce V i mA, gdy wskazanie miernika się ustali** (po kilku sekundach); skrypt zapyta o nie dopiero po zakończeniu stanu, bo w trakcie płytka nie odpowiada. Co 5 s skrypt wypisuje, ile minęło.

1. **Pętla ciągła:** płytka liczy cyfrę za cyfrę bez przerwy (cyfry z własnej pamięci, bez USB). Skrypt liczy cyfr/s z liczby wykonanych inferencji.
2. **Bezczynność:** rdzeń czeka na przerwanie w uśpieniu (`vTaskDelay`, instrukcja `waiti`).
3. **Pętla zajętości:** procesor „czeka” w pustej pętli, nie śpi.

Skrypt wypisuje: moc w każdym stanie, energię na cyfrę dla całej płytki i ponad bezczynność, cyfr na dżul, oraz linię `TABLICA` z mocą **Z**. Jeśli pomiar robisz z mocą pożyczoną od innego zespołu, uruchom `moc` i przy pytaniach o odczyt wpisz ich liczby; w sprawozdaniu napisz, od kogo i dla jakiego wariantu i zegara.

**Wiersz do tablicy wyników** (arkusz jak na lab 1–4), z linii `TABLICA`: platforma ESP32-S3; sprzęt: z linii (zegar, wariant, port); wsad 1; opóźnienie = mediana odpowiedzi przez USB w µs; przepustowość = cyfr/s z pętli ciągłej; moc = z miernika, **Z** (albo **O** z odczytu innego zespołu, z adnotacją); jak zmierzono: `cyfry_lab5.py moc`, 200 cyfr, mediana, liczenie X µs (esp_timer) i liczba taktów. Wiersz dla 240 MHz obowiązkowo; dla 80 MHz, jeśli zdążysz.

Pytania ❓:

7. Zmierzone kontra przewidziane: moc przy 240 i 80 MHz, energia na cyfrę (cała płytka i ponad bezczynność), zegar z najtańszą cyfrą. Gdzie się rozminąłeś/-aś i dlaczego?
8. Ile energii na cyfrę idzie na liczenie, a ile na „bycie włączonym”? Gdyby płytka rozpoznawała jedną cyfrę na sekundę, jaki procent energii doby to liczenie? Przy którym zegarze (240 czy 80 MHz) takie urządzenie zużyje mniej, jeśli między cyframi czeka w `waiti`, a nie śpi (porównaj swoje dwa pomiary bezczynności)? Co z tego wynika dla urządzenia na baterii (mini-projekt D1: uśpienie między cyframi)?
9. Pętla zajętości a bezczynność: ile mA różnicy? Procesor, który czeka w pętli (jak `while (!gotowe) {}` na lab 1 albo `time.sleep` kontra pętla), pobiera prawie tyle co liczący. Dlaczego więc kaskada z W5 oszczędza energię tylko wtedy, gdy drugi etap naprawdę śpi?
10. Porównaj z innymi wierszami tablicy: FPGA z lab 4 (0,2 W **O** dla całej płytki, 31,7 µs liczenia przy 8 MAC-ach: ile µJ na cyfrę?), GPU z lab 2 (70 W **O**, przy wsadzie 1 i przy dużym wsadzie) i Twój laptop z lab 1 (moc oszacuj: 15–45 W). Który sprzęt daje najwięcej rozpoznań na dżul, a który najkrótsze opóźnienie? Czy kolejność zależy od tego, czy liczymy całe urządzenie, czy nadwyżkę ponad bezczynność?

---

## Część D: stanowisko, Power Profiler Kit II (ok. 10 min, pokaz prowadzącego dla wszystkich)

Miernik USB odświeża wskazanie ok. raz na sekundę, a inferencja trwa mikrosekundy, dlatego mierzyliśmy ją pośrednio: tysiące inferencji w pętli i średnia moc. Na stanowisku prąd płytki mierzy **Power Profiler Kit II** (Nordic), 100 000 razy na sekundę, czyli co 10 µs. Układ w czasie liczenia ustawia stan wysoki na nóżce GPIO4 (podłączonej do wejścia cyfrowego PPK2), więc na wykresie widać okno jednej inferencji: skok prądu i jego pole = energia (ładunek × napięcie). Cyfra `n` przy 240 MHz trwa kilkadziesiąt µs, czyli tylko kilka próbek: zobaczysz wąski pik, nie prostokąt; dlatego prowadzący pokaże też wolniejszy wariant i krótką pętlę `b 5` (5 ms cyfra za cyfrą: ładunek z całej pętli dzielony przez liczbę cyfr).

Zapisz w sprawozdaniu: zmierzoną przez PPK2 energię jednej inferencji (wariant, zegar) i porównaj z Twoją liczbą „ponad bezczynność” z części C. Pytanie ❓ 11: dlaczego obie metody mają prawo dać różne liczby (co widzi PPK2, gdy zasila płytkę 3,3 V za stabilizatorem, a co miernik USB przy 5 V przed nim; i co, jeśli PPK2 stoi w linii 5 V)?

---

## Sprawozdanie i oddanie

`sprawozdanie_szablon.md`: przewidywania z A2 i C2 (zapisane przed pomiarem), tabele B i C1, wydruki `test` i `moc`, odpowiedzi ❓ 1–11, uwagi. Na zajęciach wypełnij przewidywania, tabele i pomiary; odpowiedzi możesz dopisać w domu. Na UPEL jedno archiwum .zip na zespół (sprawozdanie + wydruki jako tekst), z nazwiskami w nazwie. Termin: w ciągu tygodnia od zajęć.

## Poziomy zaliczenia

| Poziom | Wymagania |
|---|---|
| **podstawowy** | A: płytka odpowiada; B: tabela `warianty` i `test --wariant n` z linią `TABLICA`; C: wiersz w tablicy wyników dla 240 MHz z mocą **Z** albo **O** (od innego zespołu, z adnotacją) |
| **pełny** | + przewidywania A2 i C2 zapisane przed pomiarem, tabela `zegary`, `moc` dla dwóch zegarów (własny miernik albo pożyczony odczyt), energia PPK2 z części D, odpowiedzi ❓ 1–11 |
| **dodatkowy** | + jedno z zadań poniżej |

## Zadania dodatkowe (w domu albo na zajęciach)

- **Wagi w RAM czy we flash.** Tablice wag leżą w pamięci flash i są czytane przez pamięć podręczną (cache, W2). `python cyfry_lab5.py warianty --wagi ram` kopiuje je do wewnętrznej SRAM. Czy coś się zmienia w medianie taktów? A w pierwszej cyfrze po zmianie (uruchom `test --wagi flash --cyfr 5` i spójrz na min i max)? Wyjaśnij przez rozmiar wag (2,4 kB int8, 9,5 kB float) i pamięci podręcznej (32 kB).
- **Rozrzut i przerwania.** `test --wariant n --przerwania 1` kontra `--przerwania 0`, po 200 cyfr: min, mediana, max. Ile taktów kosztuje przerwanie zegarowe systemu (100 razy na sekundę) i jak często trafia w inferencję? Policz prawdopodobieństwo z czasu inferencji i porównaj z liczbą cyfr, w których `takty > mediana + 200`.
- **Uśpienie między cyframi (mini-projekt D1, dla wszystkich jako zadanie).** Komenda `s <ms> <n>` w oprogramowaniu robi n razy: inferencja, potem light sleep na ms milisekund. Kabel z miernikiem w **prawym** gnieździe (na lewym natywne USB rozłącza się w uśpieniu). Wyślij komendę ręcznie z terminala: `python -m serial.tools.miniterm --echo COMx 115200` (Linux/macOS: `python3`, port jak w `port`; wyjście: Ctrl+]), wpisz komendę i Enter: `s 1000 60` to minuta pracy „jedna cyfra na sekundę”. Średni prąd a bezczynność z części C: ile razy mniej? Karta katalogowa obiecuje dla samego układu ok. 0,24 mA w light sleep (nasze płytki N16R8 mają w obudowie układu 8 MB PSRAM: karta każe doliczyć ok. 0,14 mA); ile pokazuje miernik dla całej płytki i co zjada resztę?
- **Dla zespołów z ESP-IDF (mini-projekty D, instalacja część C):** zbuduj oprogramowanie z `CONFIG_NN_ANSI_C=y` (menuconfig → ESP-NN → ANSI C) i porównaj `n` z tej wersji z `n` z płytki prowadzącego; albo przenieś warstwę 2 do ESP-NN (`esp_nn_fully_connected_s8` z `out_shift` dobranym tak, żeby 10 wyników zmieściło się w int8) i zmierz, ile dało (pytanie 2).

## Ścieżka awaryjna

**`port`: „Nie widzę żadnego portu szeregowego”:** kabel tylko do ładowania (pożycz inny) albo płytka w trybie programowania (odłącz i podłącz bez dotykania przycisków). Na Windows sprawdź w Menedżerze urządzeń, w „Porty (COM i LPT)”, czy po podłączeniu pojawia się nowy port. Nic się nie pojawia na lewym gnieździe: przełóż kabel do prawego (wykrzyknik przy porcie prawego gniazda: sterownik CH343, prowadzący ma go na pendrivie). **Linux:** `Permission denied` → grupa `dialout` (`sudo usermod -aG dialout $USER`, wyloguj się i zaloguj) albo laptop sąsiada.

**`port` widzi port, ale „cisza”:** inny program trzyma port (monitor portu, drugie okno ze skryptem)? Odłącz i podłącz kabel; odczekaj 3 s. Spróbuj drugiego gniazda. Jeśli na obu cisza: na płytce nie ma naszego oprogramowania, wróć na stanowisko.

**`Brak numpy` / `Brak pyserial`:** zły Python (Linux/macOS: okno „OSS” zamiast zwykłego; Windows: `python3` zamiast `python`) albo brak pakietu: `python -m pip install pyserial`.

**`test`: „zgodnych z NumPy: 199/200” albo mniej:** napisz, które cyfry, i oddaj wydruk; linii `TABLICA` nie ma, bo wynik może pochodzić z innego oprogramowania albo wag. Sprawdź `info` (wersja `lab5 1.3`) i czy `dane/wagi_cyfry.npz` to plik z paczki.

**`zegary`: płytka nie przyjmuje `c 80`:** odpowiedź `E esp_pm_configure` oznacza inne oprogramowanie; na stanowisko.

**`moc`: wskazanie miernika skacze:** poczekaj kilka sekund (miernik uśrednia); przy pętli ciągłej wskazanie powinno się ustalić w ciągu 2–3 s. Jeśli skacze o kilkadziesiąt mA, sprawdź, czy ktoś nie dotyka płytki i czy kabel siedzi pewnie. Odczyt z dokładnością do 1 mA wystarcza.

**Płytka przestała odpowiadać po `s …` (uśpienie):** poczekaj do końca serii (n × ms); odpowiedź przychodzi po ostatnim przebudzeniu. Na lewym gnieździe (natywne USB) połączenie zrywa się w uśpieniu: to zadanie rób na prawym (port mostka).

## Słownik (pojęcia spoza informatyki, nowe na lab 5)

| Pojęcie | W jednym zdaniu |
|---|---|
| **mikrokontroler** (microcontroller, MCU) | procesor, pamięć i układy wejścia/wyjścia w jednym układzie scalonym, bez systemu operacyjnego z laptopa; ESP32-S3: dwa rdzenie Xtensa LX7 do 240 MHz, 512 kB SRAM, program w zewnętrznej pamięci flash (tu 16 MB) czytanej przez pamięć podręczną, Wi-Fi i Bluetooth (dziś wyłączone) |
| **ESP-IDF** | środowisko producenta (Espressif) do budowania programów na ESP32: kompilator GCC dla Xtensa, system FreeRTOS, sterowniki; nasze oprogramowanie jest zbudowane w wersji v5.5.6 |
| **FreeRTOS, przerwanie zegarowe** (tick) | mały system wielozadaniowy wbudowany w ESP-IDF; 100 razy na sekundę przerwanie zegarowe zabiera rdzeń na kilkaset taktów (stąd „max” większy niż mediana) |
| **licznik taktów** (cycle counter, CCOUNT) | rejestr w rdzeniu zwiększany co takt zegara; `esp_cpu_get_cycle_count()`; różnica dwóch odczytów = takty zużyte na kod między nimi, niezależnie od zegara |
| **PIE** (Processor Instruction Extensions) | instrukcje wektorowe ESP32-S3: 8 rejestrów po 128 bitów (16 liczb int8), np. `ee.vmulas.s8.accx` mnoży 16 par i dodaje do 40-bitowego akumulatora; odpowiednik AVX z lab 1; kompilator ich nie używa, używa biblioteka ESP-NN (asembler) |
| **ESP-NN** | biblioteka Espressif z jądrami sieci neuronowych (warstwa w pełni połączona, splot, …) w int8 jak TensorFlow Lite; każde jądro ma wersję ANSI C (referencyjną) i zoptymalizowaną; obie dają te same bity |
| **FPU** | jednostka zmiennoprzecinkowa; ESP32-S3 ma pojedynczej precyzji (float32) z instrukcją „pomnóż i dodaj”; podwójna precyzja (double) jest liczona programowo i jest dziesiątki razy wolniejsza |
| **flash, SRAM, pamięć podręczna** | flash: zewnętrzna pamięć nieulotna z programem i stałymi (wagami), wolna, czytana przez 32 kB pamięci podręcznej; SRAM: 512 kB szybkiej pamięci w układzie (zmienne); to hierarchia pamięci z W2 w małej skali |
| **moc, energia, µJ** | moc [W] = napięcie [V] × prąd [A]; energia [J] = moc × czas; 1 µJ = 10⁻⁶ J; 0,3 W przez 10 µs = 3 µJ (W1: energia to „przebyta droga”, moc to „prędkość”) |
| **miernik USB** | przejściówka pokazująca napięcie i prąd płynący do urządzenia; odświeża ok. raz na sekundę, rozdzielczość ok. 1 mA i 0,01 V; mierzy **całą płytkę** przed stabilizatorem (5 V), nie sam układ |
| **stabilizator napięcia** (LDO) | układ na płytce zamieniający 5 V z USB na 3,3 V dla ESP32-S3; różnicę napięć zamienia w ciepło, więc płytka pobiera z USB więcej mocy, niż zużywa układ (przy 3,3 V z 5 V: 34 % idzie w ciepło) |
| **Power Profiler Kit II** (PPK2) | przyrząd Nordic: zasila układ zadanym napięciem (0,8–5 V, do 1 A) albo mierzy prąd w cudzym zasilaniu, 100 000 razy na sekundę, z rozdzielczością od 100 nA (najmniejsze prądy) do 1 mA (największe); ma 8 wejść cyfrowych, na których widać np. nasz znacznik GPIO4 |
| **bezczynność, `waiti`, light sleep** | bezczynność: rdzeń wykonuje instrukcję czekania na przerwanie (`waiti`) i stoi, reszta układu pracuje (karta katalogowa: 33 mA przy 240 MHz zamiast 51); light sleep: zegary większości układu zatrzymane, pamięć zachowana, budzenie w ułamku ms, ok. 0,24 mA; deep sleep: prawie wszystko wyłączone, 7 µA, pamięć główna stracona |
| **race to idle** | zasada: policz jak najszybciej, a potem zaśnij; opłaca się, gdy moc „bycia włączonym” jest duża w porównaniu z nadwyżką za szybki zegar i gdy po liczeniu płytka naprawdę śpi (samo czekanie przy wysokim zegarze kosztuje więcej niż przy niskim); pełna wersja: licz szybko, czekaj wolno albo śpij; sprawdzisz ją w C2–C3 |

## Na koniec

Ten sam program w C na tym samym rdzeniu: raz liczy cyfrę w kilkanaście tysięcy taktów, raz w kilka tysięcy, bo biblioteka użyła instrukcji, których kompilator nie zna. Energia na cyfrę zależy od tego słabiej, niż się wydaje, bo płytka przez większość czasu płaci za bycie włączoną, a nie za liczenie. Na W6 ta sama historia w skali od mikrowatów w czujniku do megawatów w centrum danych; na W7 zobaczymy, co robią akceleratory, żeby liczenie było droższe od czekania.
