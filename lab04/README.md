# Lab 4 — neuron w sprzęcie: jeden MAC zamiast ośmiu

**Sprzętowe wspomaganie obliczeń AI** · 90 minut · zespoły jak dotąd · własny laptop z OSS CAD Suite i Pythonem z części A instalacji · płytka IceBreaker na chwilę do Twojego laptopa

## O co chodzi

Na pokazie 4 z W4 widziałeś/-aś sieć od cyfr na IceBreakerze: 8 jednostek MAC w blokach DSP, 380 taktów na cyfrę, odpowiedź po ok. 10 ms. Na lab 3 zbudowałeś/-aś jedną jednostkę MAC. Dziś z **jednej** takiej jednostki budujesz **całą sieć** (64 → 32 → 10, te same wagi int8 co na lab 1 i w pokazie 4). Liczy ona neuron po neuronie i wejście po wejściu. Wstawiasz ją do tej samej uprzęży z portem szeregowym co w pokazie 4, wgrywasz na płytkę i mierzysz na swoim laptopie. Wychodzi Twój pierwszy **zmierzony wiersz FPGA** do tablicy wyników.

Pytanie zajęć: **ile jest warta różnica między 1 a 8 MAC-ami?** W taktach kilka razy (policzysz dokładnie). W krzemie mniej, niż się wydaje. W czasie odpowiedzi przez port szeregowy policzysz to sam/-a, zanim zmierzysz.

- **Część A (symulacja):** dwie luki w `siec_sek.v`. Pierwsza to adres wagi i rejestry odczytu z pamięci BRAM, czyli „waga przychodzi takt po adresie”. Druga to przejście do następnego neuronu i warstwy w automacie stanów. Test porównuje układ z NumPy co do bitu.
- **Część B (synteza):** cztery warianty całego układu (1 albo 8 MAC-ów × bloki DSP albo LUT-y). Odczytujesz komórki, BRAM, DSP, Fmax i takty, a z nich czas liczenia.
- **Część C (płytka):** najpierw przewidujesz czas odpowiedzi, potem mierzysz swoją sieć i sieć z pokazu 4 na tym samym laptopie.
- **Część D (cena bitu, Python):** ile bitów na wagę wystarczy tej sieci i ile pamięci to kosztuje w układzie.

Po zajęciach będziesz umieć:

- przełożyć dwie zagnieżdżone pętle (neurony × wejścia) na automat stanów z licznikami i jednym MAC-iem;
- uwzględnić opóźnienie odczytu z pamięci BRAM: dane, adres i sygnały sterujące muszą być w tym samym takcie;
- wyjaśnić, skąd się biorą komórki, bloki BRAM i DSP całego układu, a nie tylko mnożarki;
- przewidzieć czas odpowiedzi układu za portem szeregowym (takty / zegar + bajty × 10 / szybkość portu + reszta), zmierzyć go i wyjaśnić różnicę.

## Zanim zaczniesz

- **Działające środowisko z lab 3:** OSS CAD Suite 2026-11-08 (`yosys -V` → 0.70) i cocotb (`COCOTB OK`; na Windows w Twoim Pythonie, punkt B5 instrukcji instalacji). Do części C i D potrzebny jest też Python z części A z `numpy` i `pyserial` (`python -m pip install pyserial`, jeśli go nie masz).
- Pliki rozpakowane do katalogu o **krótkiej ścieżce bez spacji** (np. `C:\swo\lab4`).
- **Dwa rodzaje Pythona:**
  - **Windows:** jedno okno. Uruchamiasz `start.bat` z OSS CAD Suite (i ewentualnie aktywujesz `swo-venv`), a potem **wszędzie piszesz `python`**. Twój Python ma cocotb, numpy i pyserial, a narzędzia FPGA bierze z pakietu.
  - **Linux i macOS:** dwa okna terminala. W oknie „OSS” (`source …/oss-cad-suite/environment`) uruchamiasz `python3 test_siec.py` i `python3 raport.py`. Ten Python ma cocotb, ale nie ma numpy. W drugim, zwykłym oknie (Python z części A) uruchamiasz `python3 przemiatanie.py` i `python3 cyfry_lab4.py`. Skrypt uruchomiony w złym oknie sam o tym powie.
- **W4 przeczytany**, przynajmniej slajdy „Warstwa 64 → 32 jako układ”, „Ile MAC-ów naraz”, „Pokaz 4: co widać” i „Stały przecinek”. Słownik pojęć jest na końcu tego pliku.
- **Płytkę wgrywam ja**, jak na lab 3. Ty dostarczasz plik, a potem dostajesz płytkę z kablem z liniami danych do swojego laptopa. Tym razem kabel służy nie tylko do zasilania: tą samą drogą idzie port szeregowy. Nie instaluj żadnych sterowników do wgrywania (Zadig). Port szeregowy płytki Windows i macOS obsługują same.

## Pliki

| Plik | Rola |
|---|---|
| `siec_sek.v` | **część A**: sieć z jednym MAC-iem; luki `A1` i `A2` |
| `test_siec.py`, `wzorzec_siec.txt` | test A w symulacji (cocotb) względem liczb z NumPy: `python3 test_siec.py` |
| `mac8.v` | jednostka MAC z pokazu 4: `acc <= acc + w*x`, waga int8, wejście 9-bitowe ze znakiem (lab 3, tylko szersze `x`) |
| `siec_cyfry.v` | sieć z **8** MAC-ami z pokazu 4 (ten sam interfejs); do porównania, nie edytujesz |
| `top_cyfry.v`, `uart.v` | uprząż z pokazu 4: port szeregowy (odbiór 64 pikseli, wysyłka 43 bajtów odpowiedzi), licznik taktów, diody; parametr `SEK` wybiera sieć |
| `wagi_sek.hex`, `bias_sek.hex`, `params_sek.vh` | wagi, biasy i przesunięcie dla `siec_sek.v` (pisze je `przemiatanie.py --zapisz`) |
| `wagi.hex`, `bias.hex`, `params.vh` | to samo w układzie pamięci dla `siec_cyfry.v` (8 wag w słowie) |
| `raport.py` | synteza + rozmieszczenie + bitstream całego układu, raport w jednej linii albo tabeli (jak na lab 3) |
| `icebreaker.pcf` | nóżki płytki (zegar, port szeregowy, diody, przycisk) |
| `cyfry_lab4.py` | **część C**: rozmowa z płytką przez port szeregowy, pomiar czasu (skrypt z pokazu 4) |
| `przemiatanie.py` | **część D**: dokładność sieci w funkcji liczby bitów wag, ta sama arytmetyka co w układzie |
| `dane/` | wagi z lab 1 (`wagi_cyfry.npz`), 200 cyfr testowych, wagi całkowite dla obu wersji |
| `test_top.py` | dla chętnych: cały układ z portem szeregowym w symulacji, bit po bicie (ok. 30 s) |
| `sprawozdanie_szablon.md` | to, co oddajesz |

## Jak pracujemy (te same trzy zasady co na lab 3)

1. **Najpierw symulacja, potem płytka.** Test sprawdza układ co do bitu z NumPy. Na płytce niczego się nie debuguje.
2. **Takty i raport zamiast stopera** tam, gdzie się da. Czas liczenia to takty / zegar. Stopera (`cyfry_lab4.py test`) używasz do tego, czego raport nie widzi: portu szeregowego, USB i systemu.
3. **Przewidywanie przed pomiarem.** Liczbę zapisujesz w sprawozdaniu, **zanim** uruchomisz pomiar. Przewidywanie zapisane po pomiarze nie jest przewidywaniem.

---

## Część A: sieć z jednym MAC-iem (ok. 30 min)

### Jak liczy `siec_sek.v`

Ta sama sieć co w Pythonie z lab 1, zapisana jako dwie pętle, które wykonuje automat stanów (gotowy w szablonie):

```
dla warstwy 1 (32 neurony po 64 wejścia), potem warstwy 2 (10 neuronów po 32 wejścia):
    dla każdego neuronu n:
        S_ZERUJ:   acc = 0
        S_MAC:     dla i = 0 … ostatnie wejście:  acc += w[n][i] * x[i]     (jedno wejście na takt)
        S_KONIEC:  ostatnie w·x dolicza się w tym takcie
        S_ODCZYT:  warstwa 1: h[n] = min(max(acc + b, 0) >> K, 255)        (aktywacja 0..255)
                   warstwa 2: wynik[n] = acc + b,  cyfra = argmax
```

Wagi leżą w pamięci `wagi`, po jednej na słowo, bo jeden MAC zużywa jedną wagę na takt. Synteza kładzie tę pamięć w blokach **BRAM** (blokach pamięci wewnątrz FPGA, W4). Blok BRAM ma jedną cechę, o którą chodzi w luce A1: **podajesz adres w jednym takcie, a słowo masz dopiero w następnym** (odczyt synchroniczny). Wszystko, co ma trafić do MAC-a razem z tą wagą (wejście `x`, sygnały `licz` i `zeruj`), musi więc przejść przez rejestr i spóźnić się o ten sam jeden takt. Jeśli tego nie zrobisz, MAC pomnoży wagę wejścia *i* przez wejście *i+1* albo zgubi pierwszą lub ostatnią parę. Wynik wyjdzie wtedy „prawie dobry”, co jest najgorszym rodzajem błędu.

| takt | stan | `i` (adres) | co wychodzi z BRAM (`w_r`) | `licz_r` | co robi MAC na końcu taktu |
|---|---|---|---|---|---|
| t | S_ZERUJ | 0 | (stare) | 0 | nic |
| t+1 | S_MAC | 0 | (stare) | 0 | `zeruj_r` = 1: acc = 0 |
| t+2 | S_MAC | 1 | w[n][0] | 1 | acc += w[n][0]·x[0] |
| t+3 | S_MAC | 2 | w[n][1] | 1 | acc += w[n][1]·x[1] |
| … | | | | | |
| t+65 | S_KONIEC | 0 | w[n][63] | 1 | acc += w[n][63]·x[63] |
| t+66 | S_ODCZYT | 0 | | 0 | (acc gotowy: odczyt neuronu n) |

### A1. Adres wagi i rejestry odczytu (15 min)

Otwórz `siec_sek.v` i znajdź komentarz `A1`. Uzupełnij:

1. `assign adr_w = …;`: adres wagi w[n][i]. Układ pamięci jest opisany przy deklaracji `wagi`: warstwa 1 pod adresem n·64 + i, warstwa 2 pod adresem 2048 + n·32 + i.
2. Jeden blok `always @(posedge clk)`, który w każdym takcie:
   - czyta `w_r` z pamięci wag (adres `adr_w`), `p_r` z pamięci pikseli (adres `i`) i `h_r` z pamięci aktywacji (adres `i[4:0]`); odczyt słowa z pamięci pisze się jak indeks tablicy, `nazwa[adres]`, tak jak `bias[adr_b]` kilkanaście linii niżej;
   - ustawia `licz_r` i `zeruj_r` tak, żeby dotarły do MAC-a razem z wagą (tabela wyżej).

Pamięci nie łącz przez `? :` przed rejestrem. Każda ma własny rejestr odczytu, a wybór „piksel czy aktywacja” jest już gotowy za nimi (`x_r`). To nie jest kaprys. Z wyborem przed rejestrem synteza w tym układzie nie potrafi położyć pamięci w BRAM i robi z nich 768 przerzutników. Sprawdziłem to: +1 500 komórek.

### A2. Do następnego neuronu (10 min)

Komentarz `A2` w stanie `S_ODCZYT`: po odczycie neuronu `n` automat ma przejść do następnego neuronu (`n + 1`, stan `S_ZERUJ`). Po ostatnim neuronie warstwy 1 przechodzi do warstwy 2, od neuronu 0, a po ostatnim neuronie warstwy 2 do `S_GOTOWE`. Numer ostatniego neuronu w bieżącej warstwie podaje `n_ost`.

Test (okno „OSS”; Windows: `python`):

```
python3 test_siec.py
```

Trzy testy, ok. 2 s:

1. **warstwa 1:** 32 aktywacje h dla cyfry nr 0 (najpierw sprawdzasz pierwszą warstwę, dopiero potem całość);
2. **cała sieć:** 10 wyników, cyfra i liczba taktów dla 20 cyfr testowych z lab 1 (`--cyfr 200`: wszystkie, ok. 15 s);
3. **start bez zerowania:** jak na płytce, gdzie po wgraniu nikt nie wciska przycisku (pamiętasz historię z pokazu 4?).

Oczekiwane: `TESTS=3 PASS=3`. Test zapisuje liczbę taktów do `wyniki/takty_sek.txt`, a `raport.py` ją stamtąd czyta. Przebiegi: `gtkwave sim_build_sek/siec_sek.fst`. Warto dodać `st`, `n`, `i`, `w_r`, `x_r`, `licz_r`, `acc` i obejrzeć przejście z neuronu do neuronu.

Dla porównania tym samym testem sprawdź sieć z 8 MAC-ami z pokazu 4 (nic nie zmieniasz, ok. 1 s):

```
python3 test_siec.py rown
```

Pytania ❓:

1. **Zanim uruchomisz test:** policz z automatu, ile taktów zajmie jedna cyfra, czyli ile na neuron warstwy 1, ile na neuron warstwy 2 i ile razem. Ile z tego to mnożenia (64·32 + 32·10), a ile narzut automatu? Porównaj z wynikiem testu i z 380 taktami wersji z 8 MAC-ami.
2. Co policzyłby MAC, gdyby `licz` szedł do niego wprost z automatu (`st == S_MAC`), bez rejestru? Prześledź tabelę wyżej: które pary (w, x) zostałyby dodane, a której by zabrakło? Dlaczego taki błąd jest gorszy niż układ, który nie liczy wcale?
3. Do MAC-a idzie `{1'b0, x_r}`, a `mac8` ma wejście `x` 9-bitowe ze znakiem. Co zrobiłaby mnożarka z aktywacją 200, gdyby wejście miało 8 bitów ze znakiem? Którą warstwę by to zepsuło, a którą nie, i dlaczego test 1 by tego nie wykrył?
4. Odczyt neuronu warstwy 1: `h = min(max(acc + b, 0) >> K, 255)` z K = 6. Największa wartość `acc + b` na wszystkich 1 797 cyfrach zbioru to 11 201. Ile to po przesunięciu? Czy nasycenie do 255 zadziała kiedykolwiek dla cyfr ze zbioru? Po co więc jest? (Podpowiedź: tryb `rysuj` w `cyfry_lab4.py` i W4, „trzy błędy stałego przecinka”.)

---

## Część B: synteza całego układu (ok. 10 min, w tym ok. 1 min czekania)

```
python3 raport.py tabela
```

Cztery wiersze: Twoja sieć z 1 MAC-iem i sieć z pokazu 4 z 8 MAC-ami, każda z mnożarkami w blokach DSP i z LUT-ów. Każdy wiersz to cały układ, który trafia na płytkę, razem z portem szeregowym. Kolumny są jak na lab 3, a do tego takty (z testu) i czas liczenia jednej cyfry. Przepisz tabelę do sprawozdania. Przy okazji powstaje `siec_sek.bin`, bitstream do wgrania. Sam ten plik (ok. 15 s): `python3 raport.py siec`.

Pytania ❓:

5. Wersja z 1 MAC-iem ma 1 blok DSP zamiast 8 i kilka razy więcej taktów, a komórek tylko trochę mniej. Gdzie jest reszta krzemu, skoro mnożarki siedzą w blokach DSP i nie są liczone jako komórki? Wymień, z czego składa się cały układ. Co w wersji z 8 MAC-ami musi wybierać jeden z 8 akumulatorów przy odczycie i ile to może kosztować?
6. BRAM: policz, ile bitów mają wszystkie wagi (2 368 wag × 8 bitów) i ile to bloków po 4 096 bitów co najmniej. Ile bloków na wagi zajmuje Twoja wersja, a ile wersja z 8 MAC-ami? Dlaczego ta druga potrzebuje więcej, choć wag jest tyle samo? (Podpowiedź: ile wag ma jedno słowo, czyli ile odczytuje się w jednym takcie.)
7. Czas liczenia jednej cyfry przy 12 MHz i przy Fmax, dla obu wersji (kolumny tabeli). Ile cyfr na sekundę zrobiłaby każda, gdyby piksele przychodziły prosto na nóżki układu? A przy mnożarkach z LUT-ów: ile komórek kosztuje jedna mnożarka 8×9 (porównaj wiersze)? Zgadza się to z lab 3?

---

## Część C: płytka i pomiar (ok. 15 min, w kolejce do stanowiska)

### C1. Przewidywanie (przed pomiarem, 3 min)

Zapisz w sprawozdaniu rachunek **czasu odpowiedzi na jedną cyfrę** dla swojej sieci i dla sieci z 8 MAC-ami:

- **transmisja:** 64 bajty do płytki + 43 bajty z powrotem; port szeregowy przesyła 10 bitów na bajt (start, 8 bitów danych, stop) z szybkością 115 200 bitów na sekundę;
- **liczenie:** takty / 12 MHz (z testu);
- **USB i system:** w pokazie 4 przy ustawionym sterowniku wyszło ok. 0,6 ms, a przy ustawieniu domyślnym na Windows ok. 6 ms (W4, slajd „Pokaz 4: co widać”). Na swoim laptopie nie wiesz, ile wyjdzie, więc zapisz założenie.

Przewiduję, że różnica między moją siecią a siecią z 8 MAC-ami wyniesie … ms, czyli … % czasu odpowiedzi.

### C2. Wgranie (stanowisko, 3 min)

Dostarcz `siec_sek.bin` (wersja z testem `PASS=3`!) jako `siec_<inicjały>.bin`, np. `siec_JK.bin`. Sposób powiem na zajęciach. Plik ma mieć 104 090 B, jak każdy bitstream iCE40UP5K. Wgrywam ja, a Ty dostajesz płytkę z kablem.

Jeśli do ok. 60. minuty test nie przechodzi, nie czekaj: mam na stanowisku wzorcowy `siec_sek.bin` i możesz zmierzyć płytkę z nim. W sprawozdaniu zaznacz „bitstream prowadzącego”. Pomiar Twojego laptopa jest wtedy tak samo prawdziwy.

### C3. Pomiar na swoim laptopie (5 min)

Podłącz płytkę kablem do swojego laptopa. Układ sam wczytuje się z pamięci flash: zielona dioda miga wolno. Na Windows pojawiają się dwa porty COM (dwa kanały układu FTDI na płytce). Port szeregowy płytki to jeden z nich, a numer nic nie mówi. Na Linuksie są to `/dev/ttyUSB0` i `1`, na macOS `/dev/cu.usbserial-…0` i `…1`. W zwykłym oknie Pythona:

```
python cyfry_lab4.py port                  # który port odpowiada?
python cyfry_lab4.py test --port COM7      # 200 cyfr: trafność, zgodność z NumPy, czasy, linia TABLICA
```

`port` wysyła jedną cyfrę na każdy port i mówi, który odpowiedział. Bajty wysłane na drugi kanał (do wgrywania) niczego nie psują. `test` wysyła 200 cyfr po jednej i za każdym razem czeka na odpowiedź. Wypisuje trafność (ma być 193/200 jak na lab 1), zgodność z NumPy co do bitu (200/200), liczbę taktów z licznika w układzie, medianę czasu odpowiedzi z rozkładem na liczenie, transmisję i resztę, a na końcu linię `TABLICA;…`. Wszystko wklej do sprawozdania. Czerwona dioda błyska przy każdej odpowiedzi, a diody na odłamywanej płytce PMOD pokazują cyfrę dwójkowo.

**Druga płytka, „R” (8 MAC-ów, pokaz 4):** pożycz ją na minutę i zmierz **na tym samym laptopie** (`port`, potem `test`). Skrypt sam rozpozna, który to układ, po liczbie taktów. Różnica tych dwóch pomiarów to czysty koszt liczenia: port, USB i system są te same.

Oddając płytki, oddaj kable. Nie zmieniaj ustawień sterownika portu (to temat mini-projektu C8). Wynik z ustawieniami domyślnymi jest poprawnym pomiarem Twojego systemu.

**Wiersz do tablicy wyników** (arkusz jak na lab 1–2), z linii `TABLICA`: platforma FPGA; sprzęt: opis z linii (płytka, układ, zegar, port, system); wsad 1; opóźnienie = mediana w µs; przepustowość w cyfrach/s; moc: 0,2 W, oznaczona **O** (szacunek z W4 dla całej płytki; jeśli przy stanowisku jest miernik USB i zmierzysz moc w trakcie `test`, wpisz swoją liczbę z oznaczeniem **Z**); jak zmierzono: `cyfry_lab4.py test`, 200 cyfr, mediana, liczenie X µs z licznika taktów. Wiersz dla swojej sieci obowiązkowo, dla płytki R jeśli mierzyłeś/-aś.

Pytania ❓:

8. Zmierzone kontra przewidziane: o ile się różnią i która składowa (liczenie, transmisja, USB i system) tłumaczy różnicę? Jaki procent czasu odpowiedzi to liczenie w Twojej sieci, a jaki w sieci z 8 MAC-ami?
9. Różnica median Twojej sieci i płytki R: zgadza się z różnicą taktów przeliczoną na czas? Jeśli nie (mniejsza, większa, ujemna), skąd to może się brać? (Podpowiedź: rozrzut min–max z wydruku i to, jak sterownik USB oddaje małe paczki danych.) Co z tego wynika dla decyzji „1 MAC czy 8” w układzie, do którego dane przychodzą portem szeregowym, a co, gdyby przychodziły prosto na nóżki (pytanie 7)?

---

## Część D: cena bitu w całej sieci (ok. 5 min, zwykły Python)

```
python przemiatanie.py --wykres
```

Tabela dla wag na 8, 7, …, 2 bitach (obie warstwy, aktywacje zawsze 8 bitów): trafność na 200 cyfrach, zgodność z float32, przesunięcie K, szerokość słowa pamięci wag, ile bitów zajmuje cała pamięć wag i ile to bloków BRAM. Słowo pamięci ma zawsze parzystą liczbę bitów: przy 3, 5 albo 7 bitach Yosys w naszej wersji zapisuje błędną zawartość bloków BRAM (symulacja kodu przechodzi, a układ po syntezie czyta spod kilkuset adresów inne wagi; sprawdziłem). Waga 5-bitowa leży więc w słowie 6-bitowym, z powielonym bitem znaku: to ta sama liczba. Arytmetyka jest ta sama co w układzie, więc to są odpowiedzi, które dałby układ. Wykres zapisuje się do `przemiatanie.png`.

Pytania ❓:

10. Od ilu bitów sieć zaczyna wyraźnie tracić? Porównaj z lewym panelem slajdu „Ile bitów wystarczy” z W4: czy to ta sama krzywa i dlaczego? Dlaczego przy 2 bitach jest tak źle (ile różnych wartości może mieć wtedy waga)?
11. Co w Twoim układzie zmniejszyłyby wagi 4-bitowe zamiast 8-bitowych, a co nie? Rozważ pamięć wag (ile bloków BRAM), mnożarkę w bloku DSP (blok ma 16×16 bitów niezależnie od tego, ile użyjesz) i mnożarkę z LUT-ów (lab 3, zadanie „cena bitu”: rośnie jak B²). Dlaczego przy wagach 4-bitowych zmienia się K? (Podpowiedź: o ile mniejsze są wagi całkowite.)

---

## Sprawozdanie i oddanie

`sprawozdanie_szablon.md`: tabele A–D, przewidywanie (z godziną zapisu albo przynajmniej przed wydrukiem pomiaru), wydruki `cyfry_lab4.py test`, odpowiedzi ❓ 1–11, uwagi. Na zajęciach wypełnij tabele i przewidywanie. Odpowiedzi możesz dopisać w domu. Na UPEL jedno archiwum .zip na zespół: sprawozdanie + `siec_sek.v` (+ `przemiatanie.png`), z nazwiskami w nazwie archiwum. Termin: w ciągu tygodnia od zajęć.

## Poziomy zaliczenia

| Poziom | Wymagania |
|---|---|
| **podstawowy** | A: `test_siec.py` z `PASS=3`; B: `raport.py siec` (wiersz z 1 MAC-iem w DSP); C: pomiar na płytce (`cyfry_lab4.py test` z Twoją siecią albo z bitstreamem prowadzącego) i wiersz w tablicy wyników |
| **pełny** | + tabela B z czterech wariantów, przewidywanie zapisane przed pomiarem, pomiar płytki R (8 MAC-ów) na tym samym laptopie, tabela D, odpowiedzi na pytania ❓ 1–11 |
| **dodatkowy** | + jedno z zadań poniżej |

## Zadania dodatkowe (w domu albo na zajęciach)

- **Wagi 4-bitowe w układzie.** `python przemiatanie.py --zapisz 4` (zwykły Python) przepisuje pliki wag, wzorzec testu i model dla skryptu (działa dla 2–8 bitów; do sprawozdania wystarczą 4). Potem `python3 test_siec.py --cyfr 200` i `python3 raport.py siec` (okno „OSS”). Ile bloków BRAM, komórek i jaki Fmax? Ile cyfr trafnych w symulacji? Porównaj z tabelą D. Jeśli zdążysz na stanowisko: `siec_sek.bin` z wagami 4-bitowymi na płytkę i `cyfry_lab4.py test` (skrypt porówna z modelem 4-bitowym). Na koniec `python przemiatanie.py --zapisz 8`, żeby wrócić.
- **Mniej taktów.** Ile taktów na cyfrę to absolutne minimum dla jednego MAC-a, który robi jedno mnożenie na takt? Zmień automat (i tylko automat oraz `zeruj_r`/`licz_r`) tak, żeby liczył mniej taktów niż wersja z szablonu, a test dalej przechodził (test ostrzeże o innej liczbie taktów niż w szablonie, to w porządku). Podpowiedź na start: czy zerowanie akumulatora musi mieć osobny stan? Ile taktów udało się urwać i o ile skróciło to czas odpowiedzi przez port szeregowy (przelicz, nie musisz mierzyć)?

## Ścieżka awaryjna

**OSS CAD Suite nie działa na Twoim laptopie:** dosiądź się do zespołu z działającym albo pracuj w Colab tak jak na lab 3 (komórka z `py3bin` w ścieżce, README lab 3). W Colab zrobisz A, B i D. Pomiar C robisz na laptopie, który ma Pythona z `pyserial`, choćby u sąsiedniego zespołu. W sprawozdaniu napisz, czyj to był laptop.

**`test_siec.py`: `RuntimeError: Command failed with return code …`:** błąd w pliku `.v` przy kompilacji. Przyczyna, z numerem linii, jest w liniach z `error:` nad tym komunikatem. Przy błędzie składni winna bywa linia wyżej (brakujący średnik albo `end`).

**Test 1: „aktywacje to x”:** akumulator nigdy nie dostał wartości (pusta luka A1 albo `zeruj_r` nigdy nie jest 1) albo automat nie dochodzi do tych neuronów (luka A2). **„brak sygnału gotowe”** z nazwą stanu: automat stoi. Najczęściej luka A2 nie przechodzi do następnego neuronu.

**Test 1: aktywacje „prawie dobre”:** przesunięcie o takt między wagą, wejściem i `licz`/`zeruj` (tabela w części A). **Test 1 przechodzi, test 2 nie:** warstwa 2, czyli adres 2048 + n·32 + i, aktywacje z pamięci `h` i odczyt.

**Ostrzeżenie testu o liczbie taktów innej niż w automacie z szablonu:** wyniki są dobre, ale automat robi o neuron za dużo albo za mało. Najczęściej warstwa 2 zaczyna się nie od neuronu 0. W symulacji to przechodzi, bo układ czyta wtedy wagi spoza tablicy (wartość nieokreślona, x), a porównanie z x niczego nie zmienia. Na płytce spod takiego adresu przyjdzie jakaś liczba i zwykle też nic się nie stanie, ale to już przypadek, nie projekt: układ liczy neuron, którego nie ma, i traci na to kilkadziesiąt taktów. Popraw przed stanowiskiem.

**`raport.py`: `UWAGA`:** przeczytaj ją, zanim zaczniesz szukać gdzie indziej. Znaczenia są te same co na lab 3 (rejestr w dwóch blokach `always`, `wire` przypisany w `always`, sygnał bez źródła). Bardzo mało przerzutników oznacza, że synteza usunęła sieć: najpierw niech przejdzie test.

**`cyfry_lab4.py`: `Brak numpy` / `Brak pyserial`:** zły Python (Linux/macOS: okno „OSS”; Windows: `python3` zamiast `python`) albo brak pakietu: `python -m pip install pyserial`.

**`cyfry_lab4.py port`: „Nie widzę żadnego portu”:** kabel tylko do ładowania (bez linii danych; dostaniesz inny) albo brak sterownika. Na Windows w Menedżerze urządzeń mają być dwa „USB Serial Port (COMx)”. Jeśli jest „nieznane urządzenie”, Windows zwykle doinstaluje sterownik FTDI sam w ciągu minuty. **Linux:** `Permission denied` → Twój użytkownik musi być w grupie `dialout` (Ubuntu, Debian) albo `uucp` (Arch): `sudo usermod -aG dialout $USER`, potem wyloguj się i zaloguj. Na zajęciach szybciej będzie zmierzyć na laptopie sąsiada.

**„odebrano 0 z 43 bajtów” / „żaden port nie odpowiedział”:** inny program trzyma port (monitor portu, drugi terminal ze skryptem)? Wciśnij raz `uBUTTON` (zerowanie) i spróbuj jeszcze raz. Zielona dioda nie miga → na płytce nie ma układu z uprzężą: wróć na stanowisko.

**„różni się od NumPy” przy pomiarze:** na płytce jest inny układ, niż myśli skrypt. Na przykład wgrałeś/-aś wersję z wagami 4-bitowymi, a w katalogu są znowu 8-bitowe (albo odwrotnie). Linii `TABLICA` skrypt wtedy nie wypisuje.

## Słownik (pojęcia spoza informatyki, nowe na lab 4)

| Pojęcie | W jednym zdaniu |
|---|---|
| **BRAM** (block RAM) | blok pamięci wewnątrz FPGA, w iCE40UP5K 30 bloków po 4 096 bitów; szerokość słowa ustalasz sam (np. 512 × 8 albo 256 × 16 bitów) |
| **odczyt synchroniczny** | adres podany w takcie t, słowo na wyjściu po zboczu, czyli w takcie t+1; tak działa BRAM; dlatego dane z pamięci są zawsze „o takt spóźnione” względem adresu |
| **automat stanów** (finite state machine, FSM) | rejestr `st` z numerem stanu i logika „w tym stanie, przy tym warunku, przejdź do tamtego”; w sprzęcie to jest pętla programu rozpisana na takty |
| **rejestr potokowy dla sterowania** | rejestr, przez który sygnał sterujący (`licz`, `zeruj`) idzie tylko po to, żeby dotrzeć do MAC-a w tym samym takcie co dane z pamięci; to samo co rejestr `iloczyn` z lab 3, tylko dla bitu sterującego |
| **stały przecinek, przesunięcie K** | liczby całkowite z umówioną skalą; `>> K` dzieli przez 2^K (tu 64), żeby aktywacja zmieściła się w 8 bitach; ReLU = „ujemne na 0”, nasycenie = „za duże na 255 zamiast zawinięcia” |
| **port szeregowy** (UART), **bod** | przesyłanie bit po bicie jednym przewodem w każdą stronę; 115 200 bodów = 115 200 bitów/s; bajt to 10 bitów (start, 8 danych, stop), czyli ok. 87 µs |
| **FTDI, latency timer** | układ na płytce, który zamienia port szeregowy na USB; sterownik po stronie komputera zbiera małe porcje danych i oddaje je programowi najpóźniej po tym czasie (Windows: domyślnie 16 ms); dlatego „USB + system” bywa większe niż transmisja |
| **uprząż** (harness) | gotowy układ dookoła Twojej sieci: odbiera piksele z portu, daje `start`, czeka na `gotowe`, odsyła wynik i liczbę taktów; z pokazu 4, ten sam w obu wersjach |
| **bitstream** | plik z konfiguracją całego układu (`.bin`, zawsze 104 090 B dla iCE40UP5K), zapisywany do pamięci flash na płytce; po podłączeniu zasilania układ wczytuje go sam |

## Na koniec

Ta sama sieć, ta sama arytmetyka i te same odpowiedzi co do bitu, a dwa różne układy: 8 MAC-ów albo jeden MAC i licznik. Na CPU taką decyzję podejmuje kompilator (albo NumPy); tu podejmujesz ją Ty, w raporcie widać jej cenę w krzemie, a w pomiarze, czy w ogóle miała znaczenie. Na lab 5 ta sama sieć liczy się na mikrokontrolerze ESP32-S3 za 25 zł, i tam zmierzymy też energię.
