# Lab 2 — GPU: kiedy wygrywa, kiedy przegrywa (i kiedy kłamie)

**Sprzętowe wspomaganie obliczeń AI** · 90 minut · zespoły z ćwiczeń 0 · Google Colab z GPU T4

## O co chodzi

Ta sama sieć od cyfr (2368 mnożeń i dodawań na cyfrę), te same wagi co na ćwiczeniach 0 i lab 1, trzecia platforma: karta graficzna. Wykład 3 (samodzielny) pokazał dwie rzeczy: przy jednej cyfrze GPU **przegrywa** z laptopem nawet ponad tysiąc razy, przy dziesięciu tysiącach cyfr **wygrywa** 2–10 razy (zależnie od tego, z czym porównujesz), ale tylko wtedy, gdy dane już są na karcie. Dziś to mierzysz i sprawdzasz, gdzie u Ciebie przecinają się te linie.

- **Część A:** sieć od cyfr w CuPy (NumPy dla karty), cztery wsady, dwa warianty: dane na karcie i z kopią przez PCIe. Powstają trzy wiersze „GPU” we wspólnej tablicy wyników i własny wykres.
- **Część B:** mnożenie macierzy jak na lab 1, ale własny **kernel** (kod dla jednego wątku, Numba CUDA) kontra biblioteka (cuBLAS). Roofline T4 z własnymi punktami.

Przy okazji trzy pułapki pomiarowe z W3 (sekcja 5), których nie było na CPU: są wbudowane w szablon, ale pytania o nie będą. Czwartą, nie w pomiarze, tylko w opisie wyniku, musisz zauważyć sam/sama (pytanie 9).

Po zajęciach będziesz umieć:

- powiedzieć, od jakiego wsadu GPU opłaca się dla danej sieci i dlaczego ta liczba zależy od tego, gdzie leżą dane,
- napisać i uruchomić prosty kernel (siatka, bloki, wątki, sprawdzenie zakresu) i zmierzyć go uczciwie (synchronizacja, rozgrzewka),
- umieścić własny pomiar na rooflinie i odczytać, co ogranicza: pamięć, arytmetyka czy narzut.

## Zanim zaczniesz

- Przeczytany **W3** (plik na UPEL) i uruchomiony `W3_pokazy.ipynb`. Test na UPEL zrobiony (nie wchodzi do oceny, ale pokaże Ci, czy coś przeoczyłeś/-aś).
- W Colab: *Środowisko wykonawcze → Zmień typ środowiska → T4 GPU*. Potem *Plik → Zapisz kopię na Dysku*. Jeśli Colab odmawia GPU (limit), patrz „Ścieżka awaryjna”.
- Plik `wagi_cyfry.npz` z lab 1 pod ręką (komórka 0 poprosi o niego).
- Wpisy do arkusza podpisujesz jak zawsze: **grupa i inicjały zespołu**. W kolumnie „sprzęt” nazwa karty (notatnik ją wypisuje; w Colab bywa inna niż T4, to też zapisz).

## Pliki

| Plik | Rola |
|---|---|
| `L2_gpu.ipynb` | szablon z lukami `TODO`: A1, A3, B1 (obowiązkowe), A5, B3 (dodatkowe) |
| `wagi_cyfry.npz` | te same wagi, co na lab 1 (plik z lab 1 jest identyczny) |
| `W3_pokazy.ipynb` | pokazy z wykładu; wyniki pokazu 1 (PCIe) i 2 (cztery wsady) przydadzą się do pytań ❓ |

## Jak mierzymy na GPU (trzy nowe zasady)

1. **Po każdym wywołaniu czekamy na kartę.** Wywołanie funkcji CuPy albo kernela wraca od razu, zanim karta skończy (W3, sekcja 5.1). Funkcje `zmierz` i `zmierz_cuda` w notatniku mają w środku `synchronize()`; nie mierz niczego bez nich.
2. **Rozgrzewka obejmuje to, co mierzysz.** Pierwsze wywołanie dla danego rozmiaru zawiera załadowanie kernela i wybór algorytmu przez bibliotekę (10–1000 ms). `zmierz` robi trzy wywołania rozgrzewkowe; jeśli zmieniasz rozmiar, rozgrzewka dzieje się od nowa.
3. **Mówimy, co jest w czasie.** Dla GPU wynik bez informacji „z kopią przez PCIe” / „dane na karcie” jest bezwartościowy. Oba warianty są poprawne; różnią się od kilkudziesięciu procent (wsad 1) do kilku razy (duży wsad).

Miary jak na ćwiczeniach 0 i lab 1: dla sieci **opóźnienie** (czas jednego wywołania; przy wsadzie 1 to czas jednej cyfry) i **przepustowość** (cyfr na sekundę), a do porównań czas na cyfrę; dla macierzy **GFLOPS** (2·N³ / czas / 10⁹) i procent szczytu karty (T4: 8 100 GFLOPS w FP32).

---

## Część A: sieć od cyfr na karcie (ok. 40 min)

### A1. Jedna linijka (5 min)

Funkcja `ukryta(xp, X, W1, b1)` ma policzyć warstwę ukrytą (32 neurony, ReLU) dla wsadu `X` (B × 64), używając modułu `xp` (`np` albo `cp`); `siec` dokłada warstwę wyjściową. To ta sama linijka, co w notatniku z ćwiczeń 0 (wariant NumPy, wsad), z `xp` zamiast `np`. Komórka sprawdza na procesorze i na karcie sumę kontrolną warstwy ukrytej i zgodność odpowiedzi z wzorcem (200/200), potem wypisuje `OK`.

Pytanie ❓: kod sieci jest identyczny dla NumPy i CuPy. Co w takim razie robi `cp.asarray(W1)` i dlaczego robimy to **raz**, przed pomiarami, a nie w funkcji `siec`?

### A2. Cztery wsady, dane na karcie (10 min)

Uruchom komórkę. Dla wsadu 1, 100, 10 000 i 100 000: NumPy na procesorze Colab i CuPy z danymi na karcie. Kolumna „maks/mediana” mówi, jak bardzo skaczą pomiary; powyżej 3× powtórz (karta w Colab jest współdzielona).

Pytania ❓:

1. Przy wsadzie 1 GPU jest **wolniejsze** od NumPy, choć dane są już na karcie i nie ma kopii przez PCIe. Z czego składa się tych ok. 200 µs? (W3, sekcje 3.3 i 2.4; CuPy uruchamia dla `siec` kilka kerneli: dwa mnożenia, dodawanie stałych, ReLU, argmax.)
2. Od jakiego wsadu GPU wygrywa z NumPy? Porównaj z prawym wykresem z W3 (sekcja 4.2).
3. Przy wsadzie 10 000 policz GFLOPS (2 · 2368 · 10 000 / czas w sekundach / 10⁹; czas całego wsadu = µs na cyfrę × 10 000 × 10⁻⁶). Jaki to procent szczytu T4? Dlaczego tak mało, skoro karta ma wreszcie co robić? (Podpowiedź: ile z tego czasu to stały koszt, który widzisz już przy wsadzie 100? Do tego intensywność tej sieci to najwyżej 16 FLOP/B, a w CuPy ok. 4; W3 sekcja 4.2.)

### A3. To samo z kopią przez PCIe (10 min)

Uzupełnij funkcję `z_kopia()`: kopia `X` na kartę (`cp.asarray`), sieć na karcie, kopia wyniku do NumPy (`cp.asnumpy`). Wagi **nie** są kopiowane ponownie (są już na karcie jako `W1g` itd.).

Pytania ❓:

4. Ile µs na cyfrę dodała kopia przy wsadzie 1, a ile przy 100 000? Dlaczego ta różnica nie jest stała? (Dwie składowe: opóźnienie transferu i przepustowość PCIe; pokaz 1 z W3 dał obie liczby dla maszyny Colab, którą wtedy dostałeś/-aś.)
5. Przy wsadzie 100 000 policz: ile bajtów jedzie przez PCIe na cyfrę i ile to trwa przy przepustowości z pokazu 1? Czy sam transfer trwa dłużej niż liczenie? Co by to znaczyło dla potoku, który czyta obrazki z dysku i wysyła je na GPU?

### A4. Wykres i tablica (10 min)

Komórka rysuje trzy linie (czas na cyfrę w funkcji wsadu) i wypisuje **trzy wiersze** do zakładki „Dane” wspólnego arkusza, pole po polu, w kolejności kolumn, jak na ćwiczeniach 0: z kopią przy wsadzie 1, z kopią przy wsadzie 10 000, na karcie przy wsadzie 10 000. Przepisz je; grupę i zespół wpisujesz sam/sama, „Zajęcia” (Lab 2) i „Platformę” (GPU) wybierasz z listy. Liczby są wypisane z przecinkiem dziesiętnym: jeśli wklejasz liczbę z kropką, arkusz potrafi zamienić ją na datę.

Pytanie ❓ 6: W tablicy kursu stoją już wiersze „CPU, Python” i „CPU, C++”. Który wiersz GPU jest uczciwym porównaniem z „C++ -ffast-math, jedna cyfra” z lab 1, a który z „NumPy, wsad”?

### A5 (dodatkowe). Mniej bajtów przez PCIe

Piksele są liczbami 0–16: mieszczą się w `uint8` (64 B na obrazek zamiast 256). Uzupełnij `z_kopia_u8()`: kopia `uint8` na kartę, zamiana na `float32` i dzielenie przez 16 **na karcie**, sieć, kopia wyniku. O ile zmalał czas na cyfrę przy 100 000? Czy zgadza się z rachunkiem z pytania 5?

---

## Część B: własny kernel kontra cuBLAS (ok. 35 min)

### B1. Kod dla jednego wątku (15 min)

Kernel `matmul_kernel` jest uruchamiany w N·N egzemplarzach (siatka bloków 16×16 wątków). Uzupełnij ciało: współrzędne wątku z `cuda.grid(2)`, sprawdzenie zakresu, pętla po k. Komórka porównuje wynik z NumPy (`OK`).

Dwie rzeczy, nad którymi trzeba się zatrzymać:

- `cuda.grid(2)` zwraca parę (x, y). **x rośnie najszybciej: sąsiednie wątki wiązki mają kolejne x.** Przy bloku 16×16 wiązka to dwa rzędy po 16 wątków (16 kolejnych x, dwie wartości y). Która współrzędna ma być wierszem `i`, a która kolumną `j`? Narysuj (jak na lab 1, B3) jeden rząd 16 wątków i adresy `A[i, k]` oraz `B[k, j]`, które czytają w jednym obrocie pętli, w obu wariantach. Który wariant to dostęp scalony (W3, sekcja 3.5)? Swój wariant zmierzysz w B2; drugi w zadaniu dodatkowym „Kolejność współrzędnych” (różnica jest kilkukrotna).
- Sprawdzenie zakresu jest konieczne, bo liczba wątków to wielokrotność rozmiaru bloku. Co się stanie bez niego dla N = 2048 (wielokrotność 16)? A dla N = 2001? Komórka sprawdza to na N = 100: jeśli jakiś wątek zapisze coś poza macierzą, wypisze `BLAD`.

### B2. Pomiar (10 min)

Komórka mierzy kernel i cuBLAS (przez CuPy), wypisuje GFLOPS, procent szczytu i dwa wiersze do zakładki **„Lab 2: GPU”** (kolumny: grupa, zespół, sprzęt, biblioteka, wariant, N, czas [s], GFLOPS). Wiersze są kompletne: wklej je od kolumny A i rozbij tekst na kolumny (*Dane → Podziel tekst na kolumny → średnik*).

Pytania ❓:

7. Twój kernel osiąga kilka procent szczytu, cuBLAS w Colab 25–50 % (karta liczy z obniżonym zegarem; pokaz 3 z W3 pokazuje, że przy zmierzonym zegarze to ok. 95 %). Twój kernel jest już „równoległy”: 4 miliony wątków. Co w takim razie robi cuBLAS, czego Twój kernel nie robi? (W3, sekcja 3.2; to ten sam krok, co między i-k-j a BLAS na lab 1.)
8. Porównaj swój naiwny kernel z **i-k-j z lab 1** na swoim laptopie (GFLOPS z arkusza). Naiwny kod na GPU kontra dobry kod na CPU: kto wygrał i ile razy? Czy to jest uczciwe porównanie (jeden rdzeń laptopa kontra cała karta)?
9. Czwarta pułapka: komórki B2 i B4 nie mają luk, ale mają błąd projektowy, który na T4 nie szkodzi, a na innej karcie by zaszkodził. Jaki? (Podpowiedź: skąd biorą się liczby `SZCZYT`, `BW` i `FP32` w notatniku, a skąd nazwa karty.)

### B3 (dodatkowe). Kafelek w buforze wspólnym

Uzupełnij dwie linijki kopiujące kafelki A i B do bufora wspólnego (`sA`, `sB`), z zerem poza zakresem. Komórka sprawdza wynik dla N = 2048 i N = 100 i dopiero wtedy mierzy. Spodziewaj się 1,5–3× wobec naiwnego kernela i wciąż kilku razy do cuBLAS. Dodatek CUDA do W3, sekcja 4, tłumaczy każdą linijkę; tam też jest pytanie, co zostało do biblioteki.

### B4. Roofline (10 min)

Komórka rysuje dachy T4 i cztery punkty: sieć przy wsadzie 1 i 10 000, Twój kernel, cuBLAS. Intensywność własnego kernela trzeba **oszacować** samemu (wskazówki w komórce; bez niej komórka się zatrzymuje); dla cuBLAS komórka podaje N/6 z wyprowadzeniem. Popraw liczby w słowniku `punkty`.

Pytania ❓:

10. Które punkty leżą pod dachem pamięci, a które pod dachem arytmetyki? Dla których **nie pomoże** karta z większą liczbą TFLOPS?
11. Punkt „sieć, wsad 1” leży daleko pod oboma dachami. Roofline nie tłumaczy, dlaczego. Co tłumaczy?

---

## Poziomy zaliczenia

| Poziom | Wymagania |
|---|---|
| **podstawowy** | A1–A4 (`OK` w A1, cztery wsady w obu wariantach, wykres, trzy wiersze w tablicy) + B1 z wynikiem `OK` dla N = 2048 i N = 100 |
| **pełny** | + B2 z wierszami w zakładce „Lab 2: GPU”, B4 z własnymi punktami, odpowiedzi na pytania ❓ (w tym 9 i 11) |
| **dodatkowy** | + A5 albo B3 |

## Zadania dodatkowe (do domu)

- **Blok i zajętość.** W B1 zmień `TPB` na (8, 8) i (32, 32). Zmierz. Który wariant jest najszybszy i dlaczego? Policz dla każdego, ile bloków i wiązek mieści SM (najwyżej 16 bloków i 32 wiązki) i ile razy blok używa tego samego wiersza A. (W3, sekcja 3.4; dodatek CUDA, pytanie 3.)
- **Kolejność współrzędnych.** W B1 zamień kolejność współrzędnych z `cuda.grid(2)` na odwrotną niż u siebie i zmierz. To jest lab 1, część B3, w wersji GPU.
- **FP16.** Zrób raz `A16, B16 = Ag.astype(cp.float16), Bg.astype(cp.float16)` i zmierz `A16 @ B16` funkcją `zmierz` (`zmierz(...)[0]` to mediana w µs), jak w pokazie 4 z W3. Ile razy szybciej (rdzenie tensorowe) i jaka różnica wyniku? Czy sieć od cyfr w FP16 daje te same odpowiedzi (sprawdź wzorzec)?
- **Sieć od cyfr jako kernel.** Dodatek CUDA, sekcja 2: jeden blok na cyfrę, 32 wątki na neuron. Porównaj z CuPy z A2. Potem pytanie 2 z dodatku (8 cyfr na blok, W1 w buforze wspólnym).
- **Lokalny model językowy.** Jeśli masz laptop z 16 GB RAM: `llama.cpp` albo `ollama` z modelem 7B w 4 bitach; zmierz tokeny na sekundę i porównaj z rachunkiem z W3 (sekcja 4.3): przepustowość DRAM / rozmiar wag (w 4 bitach ok. 4 GB, nie 14). To jest też temat mini-projektu.

## Ścieżka awaryjna

**Colab odmawia GPU** (limit darmowego planu): dosiądź się do zespołu, który GPU ma, albo użyj Kaggle (konto wymaga potwierdzenia numerem telefonu; GPU zwykle ok. 30 h tygodniowo). W Kaggle dodaj `wagi_cyfry.npz` jako zbiór danych (*Add Input → Upload*); komórka 0 sama go znajdzie.

**Bez żadnej karty:** notatnik uruchomi się na procesorze (komunikat „BRAK GPU”), kernele pójdą na symulatorze w Pythonie (bardzo wolno; w B1 i B3 jest wtedy N = 64). Zrobisz wtedy całą część A w sensie **kodu** (luki, zgodność, wykres), ale liczby nie będą pomiarem GPU; do tablicy nic nie wpisuj z tego przebiegu (prowadzący udostępni własne pomiary do pytań).

## Na koniec

Na lab 1 ta sama sieć i to samo mnożenie macierzy dały Ci kilkaset razy różnicy w zależności od tego, **kto** wykonuje wewnętrzną pętlę. Dziś dochodzi druga oś: **gdzie** są dane. Ta sama karta liczy sieć od cyfr ponad tysiąc razy wolniej (wsad 1) albo do ok. 20 razy szybciej (wsad 100 000, dane na karcie) od C++ na jednym rdzeniu laptopa (i tylko ok. 5× od NumPy ze wsadem na wszystkich jego rdzeniach), zależnie od wsadu i od tego, czy obrazki trzeba dowieźć. Pierwsze 10 minut W4 (10 listopada) to Wasze wykresy z A4 i punkty z B4, z grup, które już miały lab 2.
