# Lab 3 — pierwszy układ: od kodu do krzemu

**Sprzętowe wspomaganie obliczeń AI** · 90 minut · zespoły z ćwiczeń 0 · własny laptop z OSS CAD Suite (część B instalacji) + stanowisko z płytką IceBreaker

## O co chodzi

Na trzech platformach (Python, C++, GPU) ta sama sieć od cyfr była **programem**. Wykład 4 pokazał czwartą: **układ**, w którym nie ma instrukcji, tylko rejestry i logika połączone przewodami pod jedno zadanie. Dziś budujesz dwa takie układy od zera, oglądasz je w symulacji takt po takcie, czytasz raport syntezy (ile krzemu, jaki zegar) i wgrywasz jeden z nich na płytkę.

- **Część A:** licznik, który miga diodą. Trywialny jako program, a jednak pokaże cały tor narzędzi i pierwsze dwie liczby z raportu: ile przerzutników i jaki maksymalny zegar.
- **Część B:** jednostka MAC z wykładu (`acc <= acc + w*x`): ta sama arytmetyka, którą liczyłeś/-aś w Pythonie i C++, teraz jako kawałek sprzętu. Sprawdzasz ją względem liczb z NumPy, potem syntetyzujesz w czterech wariantach (z LUT-ów / w bloku DSP, bez potoku / z potokiem) i porównujesz komórki oraz Fmax.

Po zajęciach będziesz umieć:

- napisać i przetestować w symulacji prosty moduł w Verilogu z podzbioru z W4 (`module`, `reg`/`wire`, `always @(posedge clk)`, `<=`, `if`, parametry),
- przeprowadzić tor **symulacja → synteza → rozmieszczenie → bitstream → płytka** i wiedzieć, co robi każdy krok,
- przeczytać raport zasobów i raport czasowy: komórki, przerzutniki, DSP, Fmax, i powiedzieć, skąd się biorą te liczby,
- wytłumaczyć, dlaczego rejestr w środku ścieżki podnosi Fmax i co to kosztuje.

## Zanim zaczniesz

- **Zaliczony test z części B instrukcji instalacji** (`yosys -V` → 0.70, symulacja licznika, synteza z `24 SB_DFF`) **i z punktu B5** (`COCOTB OK`; na Windows cocotb trzeba doinstalować do swojego Pythona, dopisane 11.11). Bez tego nic dziś nie zrobisz na własnym laptopie: patrz „Ścieżka awaryjna”. **Mac z procesorem Intel:** wydania 2026-11-08 nie ma dla tego systemu; użyj 2026-11-09 (ten sam Yosys, instrukcja instalacji, punkt B1).
- Pliki laboratorium rozpakowane do katalogu o **krótkiej ścieżce bez spacji** (np. `C:\swo\lab3`).
- Terminal z aktywnym środowiskiem OSS CAD Suite (`start.bat` / `source .../environment`). Na Linuksie i macOS `python3` to w nim Python z pakietu: **ma cocotb, nie ma numpy**; testy są tak napisane, że numpy nie potrzebują.
- **Windows: wszędzie, gdzie ta instrukcja pisze `python3`, wpisuj `python`.** Python z pakietu na Windows nie ma cocotb; `python` to Twój Python z części A z cocotb doinstalowanym w punkcie B5 (jeśli używasz `swo-venv`, aktywuj je w tym samym oknie po `start.bat`).
- W4 przeczytany, przynajmniej slajdy „Dwa pojęcia spoza informatyki”, „Verilog w czterech konstrukcjach”, „Rejestr → logika → rejestr” i „Co wypisuje synteza”. Słownik na końcu tego pliku zbiera pojęcia w jednym miejscu.
- **Wgrywanie tylko na stanowisku.** Wgrywasz ze wspólnego laptopa (ma sterowniki): dostarczasz plik `blink.bin` jako `blink_<inicjały>.bin`. Układ zapisuje się w pamięci flash płytki, więc potem możesz zabrać płytkę na chwilę do swojego laptopa: USB służy wtedy tylko do zasilania (Windows może sam doinstalować sterownik portu COM; to nie przeszkadza). Nie instaluj sterowników do wgrywania (Zadig) na swoim laptopie w trakcie zajęć; łatwo coś popsuć.

## Pliki

| Plik | Rola |
|---|---|
| `blink.v` | **część A**: licznik i wybór bitu na diodę; luka `A1` |
| `test_blink.py` | test A1 w symulacji (cocotb); `python3 test_blink.py` |
| `mac.v` | **część B**: jednostka MAC; luka `B1` |
| `mac_potok.v` | MAC z rejestrem potokowym; luka `B2` |
| `test_mac.py`, `wzorzec_mac.txt` | test B1/B2 względem liczb z NumPy (64 pary: wagi neuronu nr 6 sieci od cyfr i piksele cyfry nr 0, z pokazów W4); `python3 test_mac.py`, `python3 test_mac.py potok` |
| `top_pomiar.v` | nakładka pomiarowa do syntezy MAC-a (rejestry dookoła, dane z generatora pseudolosowego); nie edytujesz |
| `raport.py` | synteza + rozmieszczenie jednym poleceniem i raport w jednej linii; `python3 raport.py --help` |
| `icebreaker.pcf` | numery nóżek płytki IceBreaker (zegar, diody, przycisk) |
| `sprawozdanie_szablon.md` | to, co oddajesz (tabele i odpowiedzi) |

## Jak pracujemy (trzy zasady, inne niż na CPU/GPU)

1. **Najpierw symulacja, potem płytka.** Testy w `test_*.py` sprawdzają układ takt po takcie względem wzorca policzonego w NumPy. Płytka tylko potwierdza, że to, co działa w symulacji, działa w krzemie; błędów się na niej nie szuka (nie da się zajrzeć do środka). Symulacja jest konieczna, ale nie zawsze wystarcza: w pokazie 4 z W4 przeszła 200/200 cyfr, a płytka milczała, bo krzem startuje od zera, a symulator od „nie wiem”.
2. **Liczby z raportu zastępują stoper.** Nie mierzymy dziś czasu. Raport mówi, **ile krzemu** (komórki, przerzutniki, bloki DSP) i **jaki najwyższy zegar** (Fmax). Czas zadania to takty / Fmax, i policzysz go na kartce.
3. **Zmiana jednej stałej to inny układ.** Każda zmiana parametru (`BITY`, `W`) wymaga nowej syntezy i daje inny raport. To jest normalny tryb pracy: syntetyzujesz kilkanaście razy w ciągu zajęć (tu: sekundy; przy dużych układach: godziny).

---

## Część A: licznik na diodzie (ok. 25 min + wgranie na stanowisku)

### A1. Uzupełnij `blink.v` (10 min)

Otwórz `blink.v`. Jest tam rejestr `licznik` o `BITY` = 24 bitach. Brakuje dwóch rzeczy (komentarz `A1`):

1. bloku `always @(posedge CLK)`, który przy każdym zboczu zegara zwiększa `licznik` o 1 (przypisanie przez `<=`);
2. przewodu `bit_led`: gdy przycisk jest puszczony (`BTN_N == 1`) najstarszy bit licznika, gdy wciśnięty bit o 3 pozycje młodszy (operator `? :`).

Test: `python3 test_blink.py`. Symuluje układ z `BITY = 6` zamiast 24 (2²⁴ taktów to za długo dla symulatora; układ jest ten sam, tylko krótszy) i sprawdza, co ile taktów zmienia stan każda dioda. Oczekiwane: `TESTS=3 PASS=3`.

Pytania ❓:

1. W kodzie nie ma pętli ani wywołania. Co w takim razie „wykonuje” linię `licznik <= licznik + 1` i jak często?
2. Zielona dioda przy `BITY = 24` zmienia stan co 2²³ taktów. Ile to sekund przy 12 MHz? Ile będzie przy `BITY = 22`?

### A2. Synteza i raport (10 min)

```
python3 raport.py blink
```

Za ok. 2 s dostaniesz jedną linię: liczba przerzutników (`FF`), tablic LUT, elementów przeniesienia (`CARRY`), komórek po rozmieszczeniu, **Fmax**, i plik `blink.bin` (ok. 104 KB). Zapisz liczby do sprawozdania. Potem:

```
python3 raport.py blink --bity 22
```

Ten bitstream trafia do osobnego pliku `blink_22.bin`; `blink.bin` zostaje z `BITY = 24` i to on idzie na stanowisko.

Pytania ❓:

3. Ile przerzutników ma układ przy `BITY = 24`, a ile przy 22? Co to mówi o tym, czym jest `reg [BITY-1:0]`?
4. Fmax wyszedł ok. 80 MHz, a płytka ma zegar 12 MHz. Co by się stało, gdyby zegar płytki był **wyższy** niż Fmax? (W4, slajd „Rejestr → logika → rejestr”.) Która ścieżka jest tu najdłuższa (podpowiedź: ile bitów ma sumator „+1”)?
5. `blink.bin` i `blink_22.bin` mają po 104 090 B, a bitstream pustego układu też. Dlaczego rozmiar bitstreamu nie zależy od tego, co w nim jest?

### A3. Wgranie na stanowisku (3 min na zespół, w kolejce)

Dostarcz `blink.bin` (wersja z `BITY = 24`) na stanowisko pod nazwą `blink_<inicjały>.bin`, np. `blink_JK.bin` (na wspólnym laptopie są pliki wszystkich zespołów). Na wspólnym laptopie, w terminalu z OSS CAD Suite robimy:

```
iceprog blink_<inicjały>.bin
```

Zapis do pamięci flash płytki trwa kilka–kilkanaście sekund (na końcu `VERIFY OK`). Potem zielona dioda miga (okres 1,4 s), czerwona dwa razy szybciej. Odłącz płytkę, zanieś do swojego laptopa i podłącz: układ sam wczyta się z pamięci flash i miga dalej. Wciśnij przycisk `uBUTTON`: zielona miga 8× szybciej. To nie jest pętla, która „sprawdza przycisk”: to multiplekser, czyli dwa przewody i wybór jednego z nich, działający cały czas.

Oddając płytkę, pokaż mi działający przycisk; zapiszę, kto wgrał.

---

## Część B: jednostka MAC (ok. 45 min)

### B1. `mac.v`: dwie linijki (10 min)

`mac` to moduł ze slajdu „Verilog w czterech konstrukcjach” W4. Uzupełnij blok `always` (komentarz `B1`): `zeruj` ma pierwszeństwo i ustawia `acc` na 0; w przeciwnym razie, gdy `licz`, `acc <= acc + w*x`.

```
python3 test_mac.py
```

Test podaje 64 pary (w, x) takt po takcie i porównuje akumulator **po każdym takcie** z sumami częściowymi policzonymi w NumPy (`wzorzec_mac.txt`). Na końcu `acc = 6163`: to ta sama liczba, którą NumPy liczy dla neuronu nr 6 i cyfry nr 0 (W4, pokaz 2; wagi z pokazów W4, z tego samego przepisu co na lab 1, ale z innego treningu, więc z Twoim `wagi_cyfry.npz` wyszłaby inna liczba). Oczekiwane `TESTS=3 PASS=3`. Test zapisał przebiegi: `gtkwave sim_build_mac/mac.fst` (na Linuksie także `surfer sim_build_mac/mac.fst`; w wydaniach na Windows i macOS Surfera nie ma). W GTKWave sygnały nie pokazują się same: w panelu po lewej u góry kliknij moduł `mac`, w liście poniżej zaznacz `clk`, `w`, `x`, `acc` i kliknij **Append**, potem **Zoom Fit** (lupa z ramką na pasku narzędzi); na `acc` prawy przycisk → *Data Format → Signed Decimal* (zamiast liczb szesnastkowych). Zobacz, jak `acc` rośnie o `w·x` przy każdym zboczu.

Pytania ❓:

6. Dlaczego `acc` ma 32 bity, skoro `w` i `x` mają po 8? Ile bitów potrzeba **na pewno** dla sumy 64 iloczynów 8-bitowych liczb ze znakiem (policz, nie zgaduj)?
7. Co by się stało, gdybyś napisał/-a `=` zamiast `<=`? (Nie musisz sprawdzać; zastanów się, co znaczy „wszystkie przypisania naraz” przy dwóch rejestrach, które czytają się nawzajem.)

### B2. `mac_potok.v`: rejestr w środku ścieżki (10 min)

Ta sama jednostka, ale między mnożarką a sumatorem jest rejestr `iloczyn`. Uzupełnij (komentarz `B2`): etap 1 zapamiętuje `w*x` i flagę `licz`; etap 2 dodaje zapamiętany iloczyn do `acc`, jeśli flaga jest ustawiona.

```
python3 test_mac.py potok
```

Test wie, że wynik pojawia się o jeden takt później, i sprawdza to samo: 64 sumy częściowe, `licz = 0` zatrzymuje, `zeruj` ma pierwszeństwo. Oczekiwane `PASS=3`. Dwie pułapki: każdy rejestr przypisuj tylko w jednym bloku `always` (w dwóch symulacja może przejść, a synteza usunie układ; `raport.py` to zgłosi), a gdy ten sam rejestr dostaje w bloku dwa `<=`, obowiązuje ostatnie.

Pytanie ❓:

8. Ile par (w, x) na sekundę przyjmuje wersja z potokiem, a ile bez (przy tym samym zegarze)? A o ile taktów później dostajesz wynik? Które z tych dwóch pojęć to przepustowość, a które opóźnienie (W2)?

### B3. Cztery warianty w syntezie (15 min)

```
python3 raport.py tabela
```

Kilka sekund: tabela z czterema wierszami: `{mac, mac_potok} × {LUT-y, DSP}` dla `W = 8`. Przepisz ją do sprawozdania. `--dsp` znaczy: pozwól syntezie użyć bloków mnożących układu (iCE40UP5K ma ich 8); bez niego mnożarka powstaje z LUT-ów. Nakładka pomiarowa (`top_pomiar.v`) dokłada w każdym wierszu ok. 70 komórek (generator danych i rejestry); porównuj wiersze między sobą.

Pytania ❓:

9. Mnożarka 8×8 z LUT-ów kontra w bloku DSP: ile komórek różnicy? Dlaczego producent układu „odlewa” mnożarkę na stałe, zamiast dać więcej LUT-ów?
10. Potok podnosi Fmax z ok. 28 do ok. 40 MHz (LUT-y, ×1,4) i z ok. 66 do ok. 97 MHz (DSP, ×1,5). Ścieżkę podzieliliśmy na dwie części, a zegar nie wzrósł 2×. Dlaczego? Co jest teraz najdłuższą ścieżką w wersji z LUT-ów? (Podpowiedź: czy obie części, mnożarka i sumator, są równie długie? W wariantach DSP porównaj kolumnę CARRY: gdzie jest sumator akumulatora w wersji bez potoku, a gdzie w wersji z potokiem? Blok DSP ma własne rejestry i własny akumulator, które Yosys wykorzystuje, gdy kod do tego pasuje.)
11. Ile komórek ma **sama** jednostka MAC 8-bitowa z LUT-ów (po odjęciu nakładki)? Ile takich jednostek zmieściłoby się w iCE40UP5K (5 280 komórek) i co to oznacza dla warstwy 64→32 sieci od cyfr, która ma 32 neurony?

### B4. Sprawozdanie i oddanie (5 min)

`sprawozdanie_szablon.md`: dwie tabele, odpowiedzi ❓, kto wgrał na stanowisku. Na zajęciach wypełnij tabele; odpowiedzi na pytania możesz dopisać w domu. Na UPEL jedno archiwum .zip na zespół (sprawozdanie + `blink.v`, `mac.v`, `mac_potok.v`), nazwiska w nazwie archiwum, termin: ___.

---

## Poziomy zaliczenia

| Poziom | Wymagania |
|---|---|
| **podstawowy** | A1 z `PASS=3`, A2 z raportami dla dwóch `BITY`, A3 (wgranie na stanowisku, potwierdzone przeze mnie; jeśli zabrakło czasu przy stanowisku, wystarczy raport), B1 z `PASS=3` |
| **pełny** | + B2 z `PASS=3`, tabela B3 z czterech wariantów, odpowiedzi na pytania ❓ 1–11 |
| **dodatkowy** | + jedno z zadań poniżej |

## Zadania dodatkowe (w domu)

- **Cena bitu.** `python3 raport.py tabela --w 4 8 12 16` (kilkanaście sekund; `--w 32` ok. pół minuty). Narysuj komórki w funkcji `W` dla wersji z LUT-ów. Czy rośnie liniowo, czy kwadratowo? Dlaczego? Co się dzieje z wariantem DSP przy `W = 4` (zajrzyj do kolumny DSP) i przy `W = 16`? Spróbuj `--w 24 --a 54` i `--w 32 --a 70` (szersze dane wymagają szerszego akumulatora, 2W + 6 bitów; bez `--a` Yosys obetnie iloczyn do 32 bitów i liczby skłamią). Ile komórek zajmuje jedna 32-bitowa mnożarka z LUT-ów i jaki ma Fmax? Ile takich zmieściłoby się w układzie?
- **Rozrzut Fmax.** Fmax z raportu zależy od ziarna rozmieszczenia (nextpnr układa komórki algorytmem z elementem losowym). Uruchom `python3 raport.py mac --seed 1`, potem `--seed 2`, …, `--seed 5` dla jednego wariantu i zapisz pięć wartości Fmax. Jaki jest rozrzut? Co to znaczy dla porównywania dwóch wariantów, które różnią się o 5 %? (To jest wymaganie z mini-projektów C.)
- **Szybciej.** Domyślnie `raport.py` każe nextpnr spełnić zegar płytki, 12 MHz. Uruchom `python3 raport.py mac --dsp --freq 60`, a potem `--freq 100`. Co raportuje nextpnr, gdy wymagany zegar jest wyższy niż Fmax? Czy to błąd, czy ostrzeżenie, i co by się stało na płytce? Czy Fmax przy `--freq 60` jest taki sam jak przy 12 (nextpnr układa komórki inaczej, gdy wie, że ma zdążyć szybciej)? Na koniec otwórz kartę katalogową układu (Lattice, *iCE40 UltraPlus Family Data Sheet*, FPGA-DS-02008, tabela „sysDSP Timing”): jaki najwyższy zegar podaje producent dla mnożarki 8×8 bez rejestru potokowego? Porównaj z Fmax, który nextpnr podał dla `mac --dsp`. Któremu źródłu wierzysz i dlaczego?

## Ścieżka awaryjna

**OSS CAD Suite nie działa na Twoim laptopie:** dosiądź się do zespołu, który ma działające (jeden terminal, dwa sprawozdania, osobne wpisy), albo pracuj w Colab. Pobranie pakietu trwa minutę; ważne, żeby do ścieżki dopisać **także `py3bin`**, bo tam jest Python z cocotb (z samym `bin` polecenie `python3` to Python Colab bez cocotb i test kończy się `ModuleNotFoundError: cocotb`):

```
!wget -q https://github.com/YosysHQ/oss-cad-suite-build/releases/download/2026-11-08/oss-cad-suite-linux-x64-20261108.tgz
!tar -xzf oss-cad-suite-linux-x64-20261108.tgz
import os
os.environ["PATH"] = "/content/oss-cad-suite/bin:/content/oss-cad-suite/py3bin:" + os.environ["PATH"]
!python3 -c "import cocotb; print('cocotb', cocotb.__version__)"
```

Potem wgraj archiwum z plikami laboratorium (ikona folderu → Prześlij), `!unzip -q <nazwa>.zip`, przejdź do katalogu poleceniem `%cd <katalog>` (samo `!cd` nie działa między komórkami) i uruchamiaj te same polecenia z `!` na początku (`!python3 test_mac.py`, `!python3 raport.py tabela`). W Colab nie obejrzysz przebiegów (brak okien; plik `.fst` możesz pobrać i otworzyć w GTKWave u siebie) i nie wgrasz na płytkę inaczej niż przez stanowisko; reszta działa.

**`python3 test_mac.py` kończy się błędem przed uruchomieniem testu:** sprawdź, czy terminal ma aktywne środowisko (`where.exe iverilog` w PowerShell, `where iverilog` w cmd, `which iverilog` na Linuksie i macOS ma wskazywać katalog `oss-cad-suite`) i czy jesteś w katalogu z plikami. Komunikat `ModuleNotFoundError: cocotb`: na Linuksie i macOS uruchomiłeś zwykły Python zamiast tego z pakietu (`which python3` ma wskazywać `oss-cad-suite`); **na Windows** odwrotnie: uruchom `python test_mac.py` (Twój Python z cocotb, punkt B5 instrukcji instalacji), nie `python3`.

**Windows: test kończy się błędem wczytania `python3XX.dll` z katalogu `…\WindowsApps\…` i „Odmowa dostępu”:** to Python z Microsoft Store; z nim symulator nie wczyta biblioteki Pythona. Zainstaluj Pythona z python.org i cocotb według punktów A1 i B5 instrukcji instalacji (`where.exe python` ma w pierwszej linii pokazywać nowego Pythona). Na zajęciach: dosiądź się do zespołu z działającym środowiskiem.

**Windows, macOS: `surfer` nie jest rozpoznawane:** w tych wydaniach go nie ma; `gtkwave sim_build_mac/mac.fst` (jak w B1).

**Test kończy się `FAIL` z komunikatem `acc = X (… wartość nieokreślona)`:** akumulator nie został nigdy przypisany; luka B1 jest pusta albo `zeruj` nie zeruje.

**Test kończy się długim komunikatem z Pythona `RuntimeError: Command failed with return code …`:** to błąd w pliku `.v`, który symulator znalazł przy kompilacji. Przyczyna, z numerem linii, jest w liniach z `error:` **nad** tym komunikatem. Przy błędzie składni winna bywa linia wyżej niż wskazana (brakujący średnik albo `end`).

**`raport.py` zgłasza błąd Yosysa:** przeczytaj ostatnie linie logu (ścieżka w komunikacie). Najczęściej: brak średnika albo `begin` bez `end`.

**`raport.py` wypisuje `UWAGA`, albo raport pokazuje 0 przerzutników:** przeczytaj uwagę, zanim zaczniesz szukać gdzie indziej. Rejestr przypisany w dwóch blokach `always`: przenieś wszystkie przypisania tego rejestru do jednego bloku. Przypisanie do `wire` w bloku `always`: zadeklaruj sygnał jako `reg` (test w symulacji zgłosi to jako błąd „is not a valid l-value”). Uwaga: `=` zamiast `<=` nie jest błędem ani ostrzeżeniem dla żadnego z narzędzi; po cichu zmienia układ (w B2 znika rejestr potokowy, a test `potok` kończy się `FAIL`).

## Słownik (pojęcia spoza informatyki, w kolejności pojawiania się)

| Pojęcie | W jednym zdaniu |
|---|---|
| **zegar, takt, zbocze** (clock, cycle, edge) | jeden sygnał 0/1/0/1 dla całego układu; zbocze = chwila przejścia 0→1, w której wszystkie rejestry przepisują wejścia; 12 MHz = 12 mln zboczy na sekundę |
| **przerzutnik, rejestr** (flip-flop, register) | przerzutnik pamięta jeden bit do następnego zbocza; rejestr = N przerzutników; `reg [23:0] licznik` to 24 przerzutniki |
| **logika kombinacyjna** | bramki i przewody między rejestrami; wynik „ustala się sam”, po chwili, bez zegara; `a + b`, `w * x`, `? :` |
| **`<=` (przypisanie nieblokujące)** | „w chwili zbocza przepisz”; wszystkie `<=` w układzie dzieją się naraz i czytają wartości sprzed zbocza, niezależnie od kolejności linii; wyjątek: dwa `<=` do tego samego rejestru w jednym takcie, wtedy obowiązuje ostatnie |
| **LUT** (look-up table) | tablica prawdy 4 wejść zapisana w 16 bitach pamięci; z LUT-ów składa się dowolna logika; iCE40UP5K ma 5 280 komórek LUT + przerzutnik |
| **łańcuch przeniesień** (carry chain) | osobny szybki przewód między sąsiednimi komórkami do sumatorów; `SB_CARRY` w raporcie |
| **blok DSP** | gotowa mnożarka 16×16 z sumatorem, „odlana” w krzemie; iCE40UP5K ma 8; bez niej mnożarka powstaje z setek LUT-ów |
| **synteza** (synthesis, Yosys) | Verilog → sieć LUT-ów, przerzutników, bloków DSP i BRAM (plik JSON) |
| **rozmieszczenie i trasowanie** (place and route, nextpnr) | przypisanie każdej komórki do miejsca w układzie i wybór przewodów; dopiero tu wiadomo, jak długie są ścieżki, więc dopiero tu jest Fmax |
| **Fmax** | najwyższa częstotliwość zegara, przy której sygnał zdąży przejść najdłuższą ścieżkę rejestr → logika → rejestr; przy wyższym zegarze układ liczy źle, nie „wolniej” |
| **bitstream** | plik z ustawieniem wszystkich przełączników i zawartością wszystkich LUT-ów (`.bin`); stały rozmiar, bo opisuje cały układ, także nieużywane części; wgrywany do pamięci flash na płytce |
| **potok** (pipeline) | rejestr wstawiony w środek długiej ścieżki: krótsze ścieżki → wyższy Fmax, wynik o takt później, przepustowość bez zmian |
| **testbench, cocotb** | program (tu: w Pythonie), który podaje układowi zegar i dane i sprawdza wyjścia; symulator (Icarus) liczy stan układu w każdym kroku |
| **przebieg** (waveform, `.fst`/`.vcd`) | zapis wszystkich sygnałów w czasie z symulacji; przeglądarka (GTKWave, na Linuksie także Surfer) rysuje je jako wykresy |

## Na koniec

Dwa układy, kilkanaście syntez, zero stoperów. Na CPU i GPU pytałeś/-aś „ile czasu”; tu pytasz „ile krzemu” i „jaki zegar”, a czas wynika z rachunku: takty na zadanie / Fmax. Dla jednej jednostki MAC: jedna para na takt przy 28–97 MHz zależnie od tego, czy mnożarka jest z LUT-ów i czy jest potok. Na lab 4 złożysz z takich jednostek całą warstwę sieci od cyfr i wybierzesz, ile ich ma pracować naraz: to jest decyzja, której na CPU i GPU nikt Ci nie dawał.