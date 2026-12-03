# Lab 1 — drabina wydajności: ten sam rachunek, kilkaset razy szybciej

**Sprzętowe wspomaganie obliczeń AI** · 90 minut · praca w zespołach z ćwiczeń 0 · własny laptop (zalecany) albo Colab

## O co chodzi

Na ćwiczeniach 0 ta sama sieć od cyfr liczyła się raz 150 µs (pętle w Pythonie), a raz 0,3 µs (NumPy, wsad), choć za każdym razem wykonywała dokładnie **2368 mnożeń i dodawań**. Na wykładzie padł bilans, z czego składa się ta różnica: brak interpretera, instrukcje wektorowe (SIMD), układ danych w pamięci, rozłożony narzut wywołania.

Dziś dodajesz te składniki **po jednym** do własnego kodu w C++ i mierzysz, co daje każdy z nich.

- **Część A:** ta sama sieć od cyfr, te same wagi, ten sam pomiar co w notatniku z ćwiczeń 0, tylko w C++. Powstaje wiersz „CPU, C++” we wspólnej tablicy wyników.
- **Część B:** trzy pętle mnożenia macierzy. Tu pojawi się efekt, którego **nie** wyjaśniał wykład 1. Twoim zadaniem jest go zmierzyć i postawić hipotezę; wyjaśnienie to temat wykładu 2.

Przy okazji odpowiemy na pytanie z końca ćwiczeń 0: **czy C++ jest szybszy od Pythona, skoro „pod spodem Pythona i tak jest C”?**

Po zajęciach będziesz umieć:

- powiedzieć, ile daje kompilacja, ile instrukcje wektorowe, a ile wsad, na podstawie **własnych** pomiarów,
- rozpoznać dwie klasyczne pułapki pomiarowe (tryb bez optymalizacji; kompilator usuwający obliczenia),
- wyrazić wydajność w jednostkach niezależnych od rozmiaru zadania (GFLOPS).

## Zanim zaczniesz

- Masz zaliczony test z **instrukcji instalacji, część A** (kompilator C++ z optymalizacją, Python z NumPy). Jeśli nie, patrz „Ścieżka awaryjna” na końcu.
- **Podłącz laptop do zasilania** i zamknij przeglądarkę z dwudziestoma kartami. Na baterii procesor zwalnia i pomiary tracą sens.
- **Windows:** polecenia z instrukcji wpisuj po jednym w linii. Domyślny terminal VS Code w Windows 10 to PowerShell 5, który nie rozumie `&&` (błąd „The token '&&' is not a valid statement separator”). Program uruchamiasz przez `.\siec_O3` (PowerShell) albo `siec_O3` (wiersz poleceń cmd); w terminalu MSYS2 tak jak w Linuksie: `./siec_O3`.
- Wpisy do arkusza podpisujesz jak na ćwiczeniach 0: **grupa i inicjały zespołu** (np. `JK+AN`), bez nazwisk. Jeśli zespół mierzy na dwóch laptopach, każdy wynik opisz w kolumnie „sprzęt” (procesor), żeby było wiadomo, który to komputer.

## Pliki

| Plik | Rola |
|---|---|
| `wagi_cyfry.h` | stałe wagi sieci od cyfr dla całego kursu + 200 obrazków testowych i wzorzec odpowiedzi (nie edytuj) |
| `siec_cyfry.cpp` | **część A**: sieć od cyfr w C++, jedna luka `TODO` |
| `siec_cyfry_numpy.py`, `wagi_cyfry.npz` | ta sama sieć w Pythonie, do porównania na tej samej maszynie (opcjonalnie) |
| `matmul.cpp` | **część B**: trzy pętle, luki `TODO` w funkcjach `mnoz_ikj`, `mnoz_kafelki`, `mnoz_omp` |
| `matmul_python.py` | część B w Pythonie: czyste pętle i NumPy (gotowy) |
| `pulapka.cpp` | program do pokazu „najszybsza pętla świata” |
| `matmul_numba.py` | ścieżka awaryjna bez C++ (i porównanie dla ciekawych) |


## Jak mierzymy (powtórka z ćwiczeń 0 i dwie nowe zasady)

1. **Rozgrzewka, powtórzenia, mediana.** Programy robią to same i wypisują też maksimum. Jeśli maksimum jest kilka razy większe od mediany, powtórz pomiar; coś innego zajmowało procesor.
2. **Wynik musi być użyty.** Oba programy wypisują sumę kontrolną. Dlaczego to konieczne, zobaczysz w pokazie „pułapka”.
3. **Nowa miara dla części B: GFLOPS.** Mnożenie macierzy N×N to N³ mnożeń i N³ dodawań, czyli 2·N³ operacji zmiennoprzecinkowych (FLOP, z wykładu). GFLOPS = 2·N³ / czas / 10⁹. Dzięki temu da się porównać pomiary dla różnych N. Programy liczą to same.

Dla części A zostają miary z ćwiczeń 0: **opóźnienie** (czas na jedną cyfrę) i **przepustowość** (rozpoznań na sekundę).

---

## Część A: sieć od cyfr w C++ (ok. 20 min)

### A1. Jedna linijka (5 min)

Otwórz `siec_cyfry.cpp`. Funkcja `rozpoznaj()` to dokładnie rachunek z notatnika ćwiczeń 0: 32 neurony × 64 wejścia, ReLU, 10 wyjść, wygrywa największe. Brakuje tej samej linijki, którą uzupełniałeś/-aś w Pythonie. Uzupełnij ją (wskazówka w komentarzu: wagi są w **jednej** tablicy, element (j, i) leży pod indeksem `j * N_WE + i`).

Skompiluj z optymalizacją i uruchom:

| Kompilator | Polecenie |
|---|---|
| g++ / clang++ (Linux, MSYS2, macOS Intel) | `g++ -std=c++17 -O3 -march=native siec_cyfry.cpp -o siec_O3` |
| clang++ (macOS, Apple M1 i nowsze) | `clang++ -std=c++17 -O3 -mcpu=native siec_cyfry.cpp -o siec_O3` |
| MSVC | `cl /std:c++17 /EHsc /O2 /arch:AVX2 siec_cyfry.cpp /Fe:siec_O3.exe` |

Program najpierw sprawdza **zgodność z wzorcem**: 200 obrazków testowych ma dać te same odpowiedzi, które dała wersja NumPy (`Zgodnosc z NumPy: 200/200 OK`). Trafność 193/200 to pomyłki **sieci**, nie Twojego kodu; tak samo było w notatniku. Dopóki nie ma 200/200, pomiar się nie uruchamia.

### A2. Trzy kompilacje tego samego pliku (10 min)

Skompiluj ten sam plik jeszcze dwa razy:

| Wariant | g++ / clang++ | MSVC |
|---|---|---|
| bez optymalizacji | `g++ -std=c++17 -O0 siec_cyfry.cpp -o siec_O0` | `cl /std:c++17 /EHsc /Od siec_cyfry.cpp /Fe:siec_O0.exe` |
| optymalizacja + instrukcje wektorowe (masz z A1) | `... -O3 -march=native ... -o siec_O3` | `... /O2 /arch:AVX2 ... /Fe:siec_O3.exe` |
| jak wyżej + zgoda na zmianę kolejności dodawań | `g++ -std=c++17 -O3 -march=native -ffast-math siec_cyfry.cpp -o siec_fast` | `cl /std:c++17 /EHsc /O2 /arch:AVX2 /fp:fast siec_cyfry.cpp /Fe:siec_fast.exe` |

Uruchom wszystkie trzy. Każdy wypisuje czas na jedną cyfrę i liczbę rozpoznań na sekundę, osobno dla „jedna cyfra naraz” i dla „wsad 200 cyfr”.

*Co robi trzecia flaga.* W liczbach zmiennoprzecinkowych (a + b) + c nie zawsze równa się a + (b + c), bo każde dodawanie zaokrągla. Kompilator musi więc sumować 64 iloczyny **po kolei, jeden po drugim**, tak jak napisałeś/-aś w pętli, choć procesor ma instrukcje mnożące i dodające 8–16 liczb naraz (SIMD z wykładu). `-ffast-math` (MSVC: `/fp:fast`) to zgoda: „możesz zmienić kolejność dodawań, godzę się na nieco inne zaokrąglenia”.

Pytania ❓:

1. Czas `-O0` a czas pętli w Pythonie z ćwiczeń 0 (albo z `siec_cyfry_numpy.py` na tej samej maszynie): ile razy? To ten sam program, tylko bez interpretera: składnik **„kompilacja”** z bilansu na wykładzie.
2. `-O3 -march=native` względem `-O0`: ile razy? A względem `-O3` bez `-march=native` (sprawdź, to jedna kompilacja więcej)? Czy sama zgoda na instrukcje wektorowe coś dała? Dlaczego nie?
3. `-ffast-math`: ile razy? To składnik **„instrukcje wektorowe”**. Czy odpowiedzi sieci się zmieniły (zgodność nadal 200/200)? Kiedy taka zgoda mogłaby być niebezpieczna?
4. Porównaj najlepszy wariant C++ z NumPy: przy jednej cyfrze i przy wsadzie. **Kto wygrał?** Z jakiego powodu wynik zależy od wsadu?
5. W NumPy wsad dawał kilkadziesiąt razy lepszą przepustowość niż pojedyncza cyfra (ćwiczenia 0: ok. 30 razy). W C++ funkcja `rozpoznaj_wsad` to zwykła pętla po cyfrach. Czy wsad coś zmienił? Dlaczego w NumPy tak, a tu nie?

### A3. Wiersz do tablicy wyników (5 min)

Do wspólnej tablicy (zakładka z ćwiczeń 0) dopisz **trzy wiersze** swojego zespołu, platforma „CPU, C++”, w kolumnie „sprzęt” procesor i wariant kompilacji (`-O0`, `-O3`, `-O3 -ffast-math`). Opóźnienie i przepustowość przepisz z linii `TABLICA;…` (wariant „jedna cyfra”). Moc: jak na ćwiczeniach 0, **O** z dokumentacji procesora (TDP) albo **?**; na laptopie nie mamy jeszcze miernika.

Jeśli masz 3 minuty: `python siec_cyfry_numpy.py` daje wiersze Pythona **na tej samej maszynie**, co jest uczciwszym porównaniem niż liczby z Colab z ćwiczeń 0.

---

## Pokaz: „najszybsza pętla świata” (5 min, na rzutniku)

`pulapka.cpp` skompilowane z `-O2` twierdzi, że miliard iteracji trwa 0,0000001 s. Obejrzyj pokaz i odpowiedz sobie na trzy pytania (program możesz uruchomić w domu, polecenia są w nagłówku pliku):

1. Co się stało z pętlą w pomiarze 1? (Jej wynik nie jest nigdzie używany.)
2. Trzecie wywołanie **wypisuje** sumę, a czas nadal jest zerowy. Jak kompilator zna sumę bez wykonania pętli?
3. Dlaczego pomiaru 2 nie da się tak „oszukać”?

Znajdź w `matmul.cpp` dwa zabezpieczenia przed tą pułapką (komentarze `zabezpieczenie nr 1` i `nr 2`). `siec_cyfry.cpp` ma te same dwa.

---

## Część B: trzy pętle mnożenia macierzy (ok. 45 min)

Teraz macierze są duże: 1024 × 1024 liczb `double`, czyli 8 MB każda, zamiast 9 KB wag sieci od cyfr. Zobaczysz, czy wnioski z części A nadal działają.

### B1. Python: czyste pętle kontra jedna linijka (5 min)

```
python matmul_python.py --watki 1
python matmul_python.py
```

Pierwsze wywołanie ogranicza bibliotekę pod NumPy do jednego wątku, drugie pozwala jej użyć wszystkich rdzeni. Zanotuj GFLOPS dla czystego Pythona, NumPy na 1 wątku i NumPy na wszystkich wątkach.

> **Wartość „NumPy, 1 wątek” to od teraz Twoje 100%**: miara tego, co potrafi *ten konkretny* komputer na jednym rdzeniu, gdy ktoś bardzo się postarał. Dalsze wyniki wyrażamy jako procent tej liczby. Nie ścigasz się z sąsiednim zespołem, tylko z własnym punktem startu.

### B2. C++: ten sam naiwny kod, trzy kompilacje (10 min)

W `matmul.cpp` działa na razie tylko wersja `naiwny` (pętle i-j-k, prosto z definicji). Skompiluj ją trzy razy, tak jak w części A, i uruchom dla N = 1024:

```
g++ -std=c++17 -O0 matmul.cpp -o mm_O0                 (MSVC: cl /std:c++17 /EHsc /Od matmul.cpp /Fe:mm_O0.exe)
g++ -std=c++17 -O2 matmul.cpp -o mm_O2                 (MSVC: ... /O2 ... /Fe:mm_O2.exe)
g++ -std=c++17 -O3 -march=native matmul.cpp -o mm_O3   (MSVC: ... /O2 /arch:AVX2 ... /Fe:mm_O3.exe)

./mm_O0 1024 naiwny 64 1
./mm_O2 1024 naiwny 64 1
./mm_O3 1024 naiwny 64 1
```

Argumenty programu: `N wariant T powtórzenia`. Wersja naiwna jest wolna (bez optymalizacji nawet kilkanaście sekund), więc tu wystarczy jedno powtórzenie; `T` na razie nie ma znaczenia.

Pytania ❓:

1. Ile razy różnią się `-O0`, `-O2` i `-O3 -march=native`? W części A optymalizacja dawała kilka razy, a `-ffast-math` jeszcze kilka–kilkanaście razy. Sprawdź `-ffast-math` także tu (jeszcze jedna kompilacja). Czy kompilator „uratował” naiwny kod tak jak w części A?
2. Porównaj najlepszy wynik naiwnego C++ z czystym Pythonem i z NumPy (1 wątek). **Kto wygrał: C++ czy Python?** Czy to dobrze postawione pytanie?
3. **Hipoteza:** skoro kod jest skompilowany i wolno mu używać instrukcji wektorowych, a mimo to osiąga ułamek procenta tego, co NumPy na tym samym rdzeniu, to na co procesor czeka? Zapisz jedno zdanie. Wrócisz do niego za chwilę.

### B3. Zamiana kolejności pętli (20 min)

Uzupełnij funkcję `mnoz_ikj` w `matmul.cpp` (wskazówki w komentarzu). Zmienia się **wyłącznie kolejność pętli**: zamiast i-j-k będzie i-k-j. Liczba mnożeń i dodawań jest identyczna.

Zanim skompilujesz, narysuj na kartce (wystarczy N = 4):

1. macierz B 4×4 jako tabelę i wpisz w każdą komórkę jej **numer w pamięci**. Macierz leży w pamięci wiersz po wierszu, więc komórka (k, j) ma numer k·N + j: w pierwszym wierszu 0, 1, 2, 3, w drugim 4, 5, 6, 7 itd.;
2. pod tabelą te same 16 komórek jako **jeden ciąg**, w kolejności numerów, tak jak leżą w pamięci;
3. strzałkami na ciągu zaznacz, po których komórkach B przechodzi najbardziej wewnętrzna pętla: w wersji naiwnej dla i = 0, j = 0 (zmienia się k), w wersji i-k-j dla i = 0, k = 0 (zmienia się j). Użyj dwóch kolorów.

Odczytaj z rysunku: o ile komórek przesuwa się odczyt B w każdym obrocie wewnętrznej pętli, w jednej i w drugiej wersji? O ile bajtów będzie to przy N = 1024 (liczba `double` zajmuje 8 B)?

```
g++ -std=c++17 -O3 -march=native matmul.cpp -o mm_O3
./mm_O3 1024 ikj
```

Program sam porównuje Twój wynik z wersją naiwną (`max|roznica| … OK`). Różnica rzędu 10⁻¹⁴ jest w porządku: inna kolejność dodawań daje inne zaokrąglenia, dokładnie o tym była mowa przy `-ffast-math`.

Teraz powtórz trzy kompilacje z B2 dla nowej wersji: `-O0`, `-O2`, `-O3 -march=native`, za każdym razem `... 1024 ikj`.

Pytania ❓:

1. Ile razy przyspieszyła wersja i-k-j względem naiwnej przy tych samych flagach? Ile operacji arytmetycznych ubyło?
2. Dla wersji naiwnej flagi kompilatora pomagały niewiele. Dla i-k-j pomagają wyraźnie. Co kompilator potrafi zrobić z pętlą `c[j] += a * b[j]`, czego nie mógł zrobić z pętlą `suma += A[i][k] * B[k][j]`? (Podpowiedź: część A, pytanie 2.)
3. W jakim trybie budują domyślnie środowiska IDE (konfiguracja *Debug* w Visual Studio, brak `-O` w g++, pusty `CMAKE_BUILD_TYPE`)? Ile Twoich dotychczasowych „pomiarów wydajności” mogło być zrobionych w tym trybie?
4. Jaki procent swoich „100%” osiągnąłeś/-aś? Ile zostało do biblioteki?
5. **Hipoteza do arkusza (obowiązkowa):** wróć do zdania z B2. Dlaczego kolejność pętli zmienia czas kilkukrotnie, choć nie zmienia liczby operacji? Jedno zdanie zespołu wpisz do kolumny „hipoteza” w arkuszu. Zestawimy je z wyjaśnieniem z wykładu 2; nie ma złych odpowiedzi, są tylko niesprawdzone.

### B4. Wpis do arkusza (5 min)

Programy wypisują linie zaczynające się od `CSV;`. Wklej je do zakładki **„Lab 1: macierze”** wspólnego arkusza (kolumny: grupa, zespół, sprzęt, język, wariant, N, czas, GFLOPS, hipoteza) **od kolumny C (sprzęt)**, a nie od A, i rozbij tekst na kolumny (Arkusze same to proponują; inaczej *Dane → Podziel tekst na kolumny → średnik*). Słowo `CSV` trafi wtedy do kolumny „sprzęt”: nadpisz je nazwą procesora, **w każdym wierszu identycznie** (najlepiej skopiuj), a w kolumnach A i B wpisz grupę i inicjały zespołu. Potrzebne wiersze: `czysty`, `numpy_1w`, `numpy`, najlepszy `naiwny`, `ikj` z `-O0` i z `-O3` (w kolumnie wariant dopisz flagę, np. `ikj_O0`), ewentualnie `kafelki`. Do tego hipoteza z B3 (wystarczy w wierszu `ikj`).

Z danych całej grupy powstanie jeden wykres: **czy wolny komputer z dobrym algorytmem wygrywa z szybkim komputerem ze słabym algorytmem, i o ile?**

---

## Poziomy zaliczenia

| Poziom | Wymagania |
|---|---|
| **podstawowy** | część A w całości (zgodność 200/200, trzy kompilacje, trzy wiersze w tablicy) + B1 + B2 |
| **pełny** | + B3 z wynikiem `OK` i pomiarami dla trzech kompilacji, hipoteza w arkuszu, wpisy CSV, odpowiedzi na pytania ❓ |
| **dodatkowy** | + jedno z zadań poniżej |


## Zadania dodatkowe (do domu)

- **Kafelki.** Uzupełnij `mnoz_kafelki`: macierze dzielimy na kafelki T×T i liczymy kafelek po kafelku. Zmierz `./mm_O3 1024 kafelki T` dla T = 16, 32, 64, 128, 256 oraz dla N = 2048. Które T wygrywa na Twojej maszynie i czy zysk względem i-k-j jest duży? Spróbuj powiązać najlepsze T z rozmiarem 24·T² bajtów (trzy kafelki liczb `double`).
- **Wiele rdzeni.** Uzupełnij `mnoz_omp`, skompiluj z `-fopenmp` (MSVC: `/openmp`). Porównaj z NumPy na wszystkich wątkach. Czy przyspieszenie jest równe liczbie rdzeni? Składnik **„wiele rdzeni”** z bilansu.
- **Klif.** Zmierz `ikj` dla N = 64, 128, 256, 512, 1024, 2048 i narysuj GFLOPS w funkcji N. Czy wydajność jest stała? Gdzie spada i ile wtedy zajmują trzy macierze?
- **Zobacz SIMD na własne oczy.** Wklej `mnoz_ikj` do Compiler Explorer (godbolt.org), ustaw `-O3 -march=native` (lub `-O3 -mavx2`) i znajdź w asemblerze rejestry `ymm`/`zmm`. Zrób to samo dla wersji naiwnej i dla pętli z `siec_cyfry.cpp` z `-ffast-math` i bez. Czym różni się kod wewnętrznej pętli?
- **float zamiast double.** Zmień typ elementów w `matmul.cpp` na `float`. O ile wzrosła wydajność i dlaczego mniej więcej o tyle?
- **Numba.** `matmul_numba.py` to te same pętle w Pythonie, kompilowane przez bibliotekę Numba przy pierwszym wywołaniu. Uzupełnij `mnoz_ikj` i porównaj z C++. Dlaczego wyniki są podobne? Co zawiera „pierwsze wywołanie”?

## Ścieżka awaryjna

**Colab (g++ jest na miejscu).** Wgraj pliki `siec_cyfry.cpp`, `wagi_cyfry.h`, `matmul.cpp`, `matmul_python.py` do sesji (ikona folderu po lewej → „Prześlij”) i w komórkach wykonuj polecenia z wykrzyknikiem, np. `!g++ -std=c++17 -O3 -march=native siec_cyfry.cpp -o siec_O3 && ./siec_O3`. Edycja pliku: dwuklik na nim w panelu po lewej. Gotowy notatnik z poleceniami: `L1_colab.ipynb`. Pamiętaj, że w Colab sprzęt nie jest Twój: zapisuj, jaki procesor dostałeś/-aś, i spodziewaj się większego rozrzutu.

**Bez C++, lokalnie.** `matmul_numba.py` zawiera te same szczeble co `matmul.cpp` (`pip install numba`). Część A wymaga C++, więc zrób ją w Colab.

## Na koniec

Policzyłeś/-aś to samo kilka razy. Różnice czasów sięgają kilku rzędów wielkości, a **liczba operacji arytmetycznych była za każdym razem identyczna**. W części A wszystko dało się wytłumaczyć bilansem z wykładu: interpreter, kompilacja, instrukcje wektorowe, wsad. W części B doszło coś nowego: sama **kolejność pętli** zmieniła czas kilkukrotnie, a kompilator sam nie umiał tego naprawić. Twoja hipoteza, dlaczego, jest w arkuszu; wyjaśnienie to temat wykładu 2.
