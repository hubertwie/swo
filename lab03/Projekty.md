# Mini-projekty: lista tematów

**Sprzętowe wspomaganie obliczeń AI** · ćwiczenia laboratoryjne · wersja z 3.11.2026

Lista jest **otwarta**: możesz zaproponować własny temat (warunki w części 5). Każdy temat da się wykonać **bez płytki w domu**: w symulacji, w Colab, na własnym laptopie albo na wypożyczonym ESP32-S3. Płytki FPGA są na stanowisku w sali; na wgranie układu dostaniesz termin.

---

## 1. Zasady

| | |
|---|---|
| **Zespół** | ten sam co na laboratoriach (para albo osoba) |
| **Waga** | 40 % oceny końcowej |
| **Ogłoszenie tematów** | lista na UPEL, omówienie na lab 3 |
| **Deklaracja tematu** | do **30.11.2026** (formularz na UPEL: temat, zespół, platforma, *co zmierzymy*) |
| **Sprawdzenie w połowie** | do 14.12, wiadomość na UPEL: co już działa, co nie, i Twoje przewidywanie wyniku (liczba, zanim ją zmierzysz) |
| **Oddanie materiałów** | na UPEL, do 9.01 (grupy z prezentacją 12 i 14.01) albo do 25.01 (grupa z prezentacją 28.01) |
| **Prezentacja** | ostatnie zajęcia (12.01, 14.01, 28.01); czas na zespół (6–10 minut, w tym 2 na pytania) podam po deklaracjach, bo zależy od liczby zespołów w grupie; slajdy w PDF na UPEL razem z materiałami |
| **Konsultacje** | ___ |

Ten sam temat może wziąć kilka zespołów. Jeśli w jednej grupie temat wybierze więcej niż jeden zespół, każdy dostanie po deklaracji własne parametry (np. rozmiar obrazu, szerokości bitowe, N, model), żeby wyniki dało się porównać, a nie skopiować; na prezentacjach to okazja do zestawienia liczb.

Nakład pracy według karty przedmiotu: **ok. 20 godzin na osobę**, poza zajęciami. Od deklaracji do prezentacji jest 6–8 tygodni, z przerwą świąteczną w środku. Tematy są dobrane tak, żeby poziom podstawowy mieścił się w 20 godzinach. Deklaracja jest wiążąca: wybierz temat, który rozumiesz, a nie pierwszy z listy. Jeśli po pięciu godzinach nic nie działa, przyjdź na konsultacje, a nie dopiero na prezentację.

## 2. Co oddajesz

1. **Kod i dane** (repozytorium albo archiwum): wszystko, co pozwala powtórzyć pomiar, z plikiem `README` „jak uruchomić”. Surowe wyniki pomiarów jako CSV.
2. **Karta wyniku** (jedna strona): pytanie, metoda, tabela z liczbami, jeden wykres, trzy zdania wniosków, trzy zdania o tym, czego nie udało się zrobić lub zmierzyć, **schemat potoku** (skąd przychodzą dane, gdzie są liczone, dokąd trafiają, z czasem każdego etapu i wskazanym najwolniejszym), i **źródła**: skąd wziąłeś każdą liczbę, której nie zmierzyłeś (karta katalogowa, dokumentacja, artykuł; z adresem).
3. **Wiersz do tablicy wyników** (jeden lub więcej). Przy tematach, które nie dotyczą sieci od cyfr, zamiast „rozpoznań na sekundę” podajesz własną jednostkę (pikseli/s, tokenów/s, próbek/s), a kolumny *opóźnienie*, *przepustowość*, *moc* i *zmierzone/oszacowane* wypełniasz tak samo.
4. **Slajdy** (do 8).

## 3. Jak jest oceniany projekt (40 punktów procentowych)

| Element | Punkty | Co liczy się najbardziej |
|---|---|---|
| **Działa i jest sprawdzone** | 10 | wynik zgodny z modelem referencyjnym (NumPy, scikit-learn, plik wzorcowy); test, który to pokazuje |
| **Pomiar** | 12 | rozgrzewka, powtórzenia, mediana i rozrzut; wiadomo, co dokładnie jest w zmierzonym czasie; każda liczba ma oznaczenie *zmierzone / oszacowane*; wiersz w tablicy. W tematach symulacyjnych (C) zamiast powtórzeń czasu: liczba taktów z symulacji sprawdzona rachunkiem i Fmax z nextpnr dla kilku ziaren rozmieszczenia (`--seed`), bo wynik rozmieszczenia zmienia się od przebiegu do przebiegu |
| **Analiza** | 12 | porównanie z przewidywaniem (roofline, liczba MAC, przepustowość pamięci, energia na operację); wyjaśnienie, skąd rozbieżność; co ogranicza wynik; parametry sprzętu wzięte z dokumentacji, ze źródłem |
| **Prezentacja i materiały** | 6 | zmieszczenie się w czasie, jedna teza, jeden wykres, odpowiedzi na pytania; `README` pozwala powtórzyć wynik |

**Poziom podstawowy** (ok. 60 % punktów): implementacja referencyjna plus wersja przyspieszona, jeden rzetelny pomiar, wiersz do tablicy, karta wyniku. Każdy temat ma poniżej opisany swój poziom podstawowy.

Oceniam rozumienie, nie wielkość przyspieszenia. Projekt, w którym przyspieszenie wyszło 1,3× i jest dobrze wyjaśnione, dostaje więcej punktów niż projekt z „100×” bez synchronizacji GPU.

## 4. Tematy

Każdy opis ma te same pola. **Trudność:** ★ (jeden obszar, dobrze znane narzędzia), ★★ (dwa obszary albo nowe narzędzie), ★★★ (sprzęt lub narzędzia poza kursem; może się nie udać, co jest wliczone w ocenę, jeśli jest udokumentowane).

Oznaczenia platform: **L** własny laptop, **C** Colab, **S** symulacja (OSS CAD Suite: Icarus/Verilator, cocotb, Yosys, nextpnr), **F** stanowisko FPGA w sali (wgranie na termin), **E** ESP32-S3 (wypożyczony).

### A. Procesor i pamięć

**A1. Sieć od cyfr w int8 na procesorze** · ★ · L

- *Co robisz:* kwantyzujesz wagi i aktywacje sieci z lab 1 do 8 bitów (post-training quantization, PTQ), piszesz wersję int8 w C++ (albo NumPy) i sprawdzasz, czy kompilator wektoryzuje ją instrukcjami SIMD (raport kompilatora: `-fopt-info-vec` w GCC, `-Rpass=loop-vectorize` w clang, albo podgląd kodu maszynowego). Porównujesz czas na cyfrę i dokładność z wersją FP32.
- *Na start:* wagi z lab 1, szablon C++ z lab 1.
- *Pomiar:* czas na cyfrę (wsad 1 i wsad 1000) FP32 i int8; dokładność na 200 cyfrach; liczba instrukcji wektorowych w kodzie wynikowym.
- *Poziom podstawowy:* działająca wersja int8 z tą samą liczbą poprawnych rozpoznań ±2, jeden pomiar.
- *Ryzyko:* kompilator może nie zwektoryzować pętli po int8 bez przestawienia danych; to jest część wyniku, nie porażka.

**A2. Symulator pamięci podręcznej a Twoje pomiary z lab 1** · ★★ · L

- *Co robisz:* piszesz symulator pamięci podręcznej (cache) w Pythonie: ślad adresów z własnych pętli mnożenia macierzy (i-j-k, i-k-j, kafelki), dwa poziomy (L1 i L2) o rozmiarach i liczbie dróg Twojego procesora, liczniki trafień i chybień. Z liczby chybień i opóźnień poziomów przewidujesz czas, a potem mierzysz te same pętle w C++ na swoim laptopie dla wielu N, w tym przypadek konfliktowy z W2 (N = 1000 a 1024). Pytanie: na ile tak prosty model tłumaczy zmierzone różnice i czego nie widzi (prefetcher, instrukcje wektorowe).
- *Na start:* szablon symulatora z lukami, Twoje kody z lab 1.
- *Pomiar:* współczynnik chybień L1 i L2 dla każdej wersji pętli i rozmiaru N; zmierzony czas (to jest Twój wiersz do tablicy: GFLOPS dla każdej wersji); wykres przewidywanie–pomiar.
- *Poziom podstawowy:* symulator dwupoziomowy, trzy wersje pętli, co najmniej 5 wartości N z przypadkiem konfliktowym, wykres przewidywanie–pomiar.
- *Ryzyko:* ślad adresów dla N = 1024 ma miliardy wpisów; trzeba próbkować albo symulować mniejsze N i argumentować skalowanie.

**A3. Splot 2D na procesorze: trzy drogi do tego samego wyniku** · ★★ · L

- *Co robisz:* splot (konwolucję) obrazu z jądrem 3×3 i 7×7 w trzech wersjach: naiwne pętle w C++, im2col + mnożenie macierzy (BLAS), filtr rozdzielny (separable). Porównujesz z OpenCV lub SciPy.
- *Na start:* obrazy testowe, funkcja referencyjna w NumPy.
- *Pomiar:* pikseli na sekundę dla każdej wersji i rozmiaru jądra; intensywność arytmetyczna każdej wersji i punkt na rooflinie laptopa (szczyt z lab 1).
- *Poziom podstawowy:* dwie wersje, zgodność wyniku z referencją, jeden pomiar.
- *Ryzyko:* im2col dla dużego obrazu nie mieści się w pamięci podręcznej, wynik może zaskoczyć; policz, zanim zmierzysz.

**A4. Lokalny model językowy: tokeny na sekundę, przewidywanie i pomiar** · ★★ · L + C

- *Co robisz:* uruchamiasz mały model językowy (np. 1–3 mld parametrów, llama.cpp) na dwóch–trzech różnych komputerach i na GPU w Colab. Przed pomiarem przewidujesz tokeny/s z rozmiaru modelu i przepustowości pamięci (W3, sekcja 4.3), potem mierzysz. Sprawdzasz wpływ kwantyzacji (4 i 8 bitów).
- *Na start:* instrukcja uruchomienia llama.cpp, wzór z W3.
- *Pomiar:* tokeny/s w fazie generowania (nie wliczając wczytania modelu) i osobno w fazie czytania polecenia (prompt), dla 2–3 wariantów modelu i 3 maszyn; moc z `nvidia-smi` albo oszacowana.
- *Poziom podstawowy:* trzy maszyny (w tym GPU w Colab), jeden model w dwóch kwantyzacjach, tabela przewidywanie–pomiar. Pojedynczy pomiar na własnym laptopie to zadanie dodatkowe lab 2, nie projekt.
- *Ryzyko:* model 7B w 4 bitach zajmuje ok. 4 GB: na laptopie z 8 GB RAM ledwo się mieści i system zacznie korzystać z dysku, co zafałszuje pomiar; w 16 bitach (ok. 14 GB) nie zmieści się wcale. Dobierz rozmiar do sprzętu i podaj, ile pamięci było wolne.

### B. GPU (Colab)

**B1. Własne mnożenie macierzy na GPU: od naiwnego kernela do kafelków w rejestrach** · ★★ · C

- *Co robisz:* zaczynasz tam, gdzie kończy się dodatek CUDA do W3: kafelki w buforze wspólnym są tam gotowe. Twoja część to **kafelek wyników w rejestrach**: każdy wątek liczy nie jeden element C, tylko kilka (2×2, potem 4×4), więc każda liczba sprowadzona z bufora wspólnego jest użyta kilka razy. Dalej, dla chętnych: szersze odczyty i podwójne buforowanie. Każdy krok jako punkt na rooflinie T4.
- *Na start:* kernel `matmul_kafelki` z dodatku CUDA (sekcja 4) jako punkt odniesienia; Twój notatnik z lab 2. Uruchomienie gotowego kernela z dodatku nie jest częścią projektu.
- *Pomiar:* GFLOPS i procent szczytu dla każdej wersji, N = 1024–4096; porównanie z kernelem z dodatku i z cuBLAS; zegar karty w trakcie pomiaru (`nvidia-smi`), bo od niego zależy „szczyt”.
- *Poziom podstawowy:* kafelek 2×2 w rejestrach zgodny z NumPy także dla N niebędącego wielokrotnością bloku, pomiar wobec kernela z dodatku, punkt na rooflinie.
- *Ryzyko:* kafelek w rejestrach łatwo zepsuć indeksami; test względem NumPy po każdym kroku. Zysk może być mniejszy, niż się spodziewasz: to też jest wynik, jeśli umiesz powiedzieć, co ogranicza.

**B2. Cała sieć od cyfr w jednym kernelu (fuzja)** · ★★ · C

- *Co robisz:* dodatek CUDA do W3 (sekcja 2) ma gotowy kernel liczący całą sieć dla jednej cyfry (blok na cyfrę) i w pytaniu 2 trzy poprawki: 8 cyfr na blok, wagi `W1.T` dla dostępu scalonego, wagi w buforze wspólnym. Wprowadzasz je **po jednej** i mierzysz, ile daje każda; potem rozkładasz czas jednej cyfry (wsad 1) na składniki: uruchomienie kernela, kopie przez PCIe, liczenie. Odpowiadasz na pytanie: od jakiego wsadu jeden kernel wygrywa z CuPy i dlaczego przy wsadzie 1 różnica jest mała.
- *Na start:* kernel z dodatku CUDA (sekcja 2), wagi, notatnik z lab 2. Samo uruchomienie kernela z dodatku to zadanie dodatkowe lab 2, nie część projektu.
- *Pomiar:* µs na cyfrę w funkcji wsadu (1, 100, 10 000, 100 000): CuPy, kernel z dodatku i każda poprawka osobno, na jednym wykresie; energia na cyfrę z mocy `nvidia-smi` (oznaczona jako oszacowana, jeśli przebieg trwa krócej niż kilkadziesiąt sekund).
- *Poziom podstawowy:* trzy poprawki z pytania 2, każda zmierzona osobno, 200/200 zgodności, wykres dla czterech wsadów.
- *Ryzyko:* przy wsadzie 1 i tak dominuje uruchomienie kernela; wynik „poprawka nic nie dała” jest poprawnym wynikiem, jeśli umiesz go wyjaśnić.

**B3. Splot 2D na GPU: własny kernel, im2col + cuBLAS, cuDNN** · ★★ · C

- *Co robisz:* to samo zadanie co A3, ale na karcie: naiwny kernel (wątek na piksel), wersja z buforem wspólnym (kafelek obrazu z obrzeżem), im2col + mnożenie w CuPy, na koniec PyTorch (`conv2d`, pod spodem cuDNN).
- *Na start:* obrazy, funkcja referencyjna.
- *Pomiar:* pikseli na sekundę, intensywność arytmetyczna i roofline; koszt transferu obrazu przez PCIe osobno.
- *Poziom podstawowy:* naiwny kernel zgodny z referencją, porównanie z PyTorch.
- *Ryzyko:* obrzeże (halo) kafelka to najczęstszy błąd; zacznij od obrazu 16×16, który da się sprawdzić ręcznie.

**B4. Precyzja na rdzeniach tensorowych: FP32, FP16, INT8** · ★★ · C

- *Co robisz:* bierzesz gotową sieć z wytrenowanymi wagami z biblioteki torchvision (np. ResNet-18 albo MobileNetV2, rozpoznawanie obrazów ImageNet) i uruchamiasz inferencję w FP32, FP16 (autocast) i INT8 (TensorRT). Sieć musi być na tyle duża, żeby karta naprawdę liczyła: na sieci od cyfr albo małej sieci dla MNIST rdzenie tensorowe nie mają czego przyspieszać. Trening nie jest częścią projektu.
- *Na start:* notatnik z gotowym modelem i 1000 obrazów walidacyjnych.
- *Pomiar:* obrazów na sekundę i zgodność odpowiedzi z FP32 dla każdej precyzji i trzech wsadów; moc z `nvidia-smi`, obrazów na dżul; od jakiego wsadu FP16 zaczyna wygrywać i dlaczego nie od razu.
- *Poziom podstawowy:* FP32 i FP16, pomiar z synchronizacją, zgodność odpowiedzi, wykres przepustowość–wsad.
- *Ryzyko:* zwykły PyTorch liczy INT8 tylko na procesorze; na karcie potrzebny jest TensorRT (albo torch-tensorrt), co w Colab bywa kapryśne; jeśli nie zadziała, INT8 na procesorze z uczciwą adnotacją.

**B5. Kiedy GPU przegrywa: PCIe, małe wsady, strumienie** · ★★ · C

- *Co robisz:* na lab 2 wyszło, że z kopią przez PCIe karta przegrywa z dobrym laptopem przy każdym wsadzie. Próbujesz to zmienić dwiema technikami spoza lab 2: pamięć przypięta (pinned memory: obszar pamięci komputera, którego system nie przenosi, więc karta może go czytać bezpośrednio) i nakładanie kopiowania na liczenie w kilku strumieniach CUDA (streams): kiedy karta liczy jedną porcję cyfr, następna już się kopiuje.
- *Na start:* notatnik z lab 2 (część A, w tym A5 z uint8). Wykres przecięcia i uint8 z lab 2 są punktem wyjścia, nie częścią projektu.
- *Pomiar:* µs na cyfrę w funkcji wsadu dla 4 wariantów (zwykła pamięć, przypięta, przypięta + strumienie, z uint8 i bez); przepustowość PCIe zmierzona (GB/s) i porównana z katalogową; oś czasu z profilera (`nsys` albo profiler CuPy), na której widać, czy kopia i liczenie naprawdę się nakładają.
- *Poziom podstawowy:* pamięć przypięta i dwa strumienie z nakładaniem, wykres przecięcia z czterema wariantami.
- *Ryzyko:* w maszynie wirtualnej Colab PCIe jest wolne i niestabilne; mierz wielokrotnie i pokazuj rozrzut.

**B6. Kto karmi kartę: przygotowanie zdjęć jako wąskie gardło** · ★★ · C

- *Co robisz:* sieć rozpoznająca zdjęcia nie dostaje gotowych tablic liczb, tylko pliki JPEG. Zanim karta cokolwiek policzy, każdy plik trzeba zdekodować (zamienić skompresowane dane na piksele), zmniejszyć, przyciąć i znormalizować. Mierzysz, ile zdjęć na sekundę liczy sama sieć (gotowy ResNet-18 na T4, dane już na karcie), a ile cały potok od pliku do odpowiedzi, kiedy przygotowanie robi procesor. Potem przenosisz dekodowanie i zmniejszanie na kartę i sprawdzasz, które ogniwo potoku ogranicza wynik teraz.
- *Na start:* notatnik z gotowym modelem (ten sam co w B4) i zdjęcia z Imagenette (bezpłatny podzbiór ImageNet: ok. 4000 zdjęć walidacyjnych w pełnej rozdzielczości).
- *Pomiar:* zdjęć na sekundę dla: samej sieci; potoku z przygotowaniem na procesorze przy 0, 1 i 2 procesach pomocniczych (`DataLoader(num_workers=…)`); potoku z dekodowaniem na karcie (`torchvision.io.decode_jpeg(..., device="cuda")` dla listy plików naraz). Do tego czas każdego etapu na jedno zdjęcie, bajty przesłane przez PCIe w obu wariantach (plik JPEG a zdekodowane piksele) i obciążenie procesora i karty w trakcie (`top`, `nvidia-smi`).
- *Poziom podstawowy:* sama sieć, przygotowanie na procesorze dla dwóch wartości `num_workers`, dekodowanie na karcie, rozkład czasu na etapy i odpowiedź, które ogniwo ogranicza każdy wariant. Odpowiedzi sieci zgodne między wariantami: dekodery różnią się o pojedyncze wartości pikseli, więc kilka różnic na kilka tysięcy zdjęć jest dopuszczalne, ale trzeba je policzyć. Poziom pełny: biblioteka NVIDIA DALI (cały potok przygotowania na karcie) i rachunek z prawa Amdahla (W2): ile dałaby dwa razy szybsza karta przy każdym wariancie przygotowania.
- *Ryzyko:* darmowy Colab ma 2 rdzenie procesora, więc przygotowanie na procesorze wyjdzie tam szczególnie wolne; to jest wynik, ale podaj, ile rdzeni miałeś. Zdjęcia skopiuj na dysk maszyny (`/content`), bo czytanie z Google Drive potrafi być wolniejsze niż wszystko inne. T4 nie ma sprzętowego dekodera JPEG (ma go np. A100), więc część dekodowania i tak zostaje na procesorze. `decode_jpeg` jest w nowszych wersjach torchvision oznaczone jako przestarzałe na rzecz biblioteki TorchCodec; działa, ale zapisz wersję.

### C. FPGA w symulacji (opcjonalnie: wgranie na stanowisku)

Wszystkie tematy C robi się w OSS CAD Suite z testami cocotb względem modelu NumPy. Wgranie na IceBreaker (iCE40UP5K) albo Tang Mega (Gowin EDA Education, bezpłatne) jest poziomem pełnym, nie podstawowym; wyjątkiem jest C8, w którym pomiar na płytce jest sednem tematu. Raport zasobów jest wymagany zawsze: liczbę elementów logicznych (LUT) i bloków mnożących (DSP) podaje Yosys po syntezie, a maksymalną częstotliwość zegara (Fmax) dopiero nextpnr po rozmieszczeniu układu (place and route), bo zależy od długości połączeń; w Gowin EDA oba raporty są w jednym projekcie.

**C1. Sieć binarna (XNOR + popcount) dla cyfr 8×8** · ★★ · S (+F)

- *Co robisz:* sieć, w której wagi i aktywacje mają 1 bit: mnożenie zastępuje XNOR, sumowanie: zliczanie jedynek (popcount). Piszesz warstwę w Verilogu, testujesz względem modelu NumPy, porównujesz zasoby z wersją stałoprzecinkową z lab 4.
- *Na start:* notatnik, który trenuje sieć binarną na cyfrach 8×8 i zapisuje wagi (uruchamiasz jako gotowiec; trening nie jest częścią projektu), model NumPy sieci binarnej, szablon modułu, uprząż z lab 4.
- *Pomiar:* LUT, przerzutniki, DSP (powinno być 0), Fmax; takty na cyfrę; dokładność sieci binarnej a stałoprzecinkowej; na stanowisku: opóźnienie zmierzone przez uprząż.
- *Poziom podstawowy:* jedna warstwa binarna zgodna z modelem, raport syntezy, porównanie zasobów z lab 4.
- *Ryzyko:* sieć binarna na cyfrach 8×8 może mieć wyraźnie niższą dokładność; to jest temat projektu, nie jego porażka.

**C2. Filtr obrazu „w locie”: Sobel lub Gauss 3×3 na strumieniu pikseli** · ★★ · S (+F)

- *Co robisz:* układ, który przyjmuje jeden piksel na takt i wypuszcza jeden piksel wyniku na takt, z dwoma buforami linii (line buffers) i oknem 3×3. Symulacja: obraz z pliku PNG wchodzi przez cocotb, wynik zapisuje się do PNG.
- *Na start:* uprząż cocotb „PNG → układ → PNG”, model referencyjny w NumPy, obrazy testowe.
- *Pomiar:* pikseli na takt (powinno być 1) i na sekundę przy Fmax z raportu; opóźnienie w taktach od wejścia do pierwszego poprawnego piksela; LUT/BRAM; porównanie z OpenCV na laptopie (pikseli/s).
- *Poziom podstawowy:* działający Sobel w symulacji z poprawnym obrazem wyjściowym (wynik jako |gx| + |gy| obcięte do 255, bo pierwiastek jest w sprzęcie drogi; różnica względem tak samo liczonego wzorca NumPy = 0 poza brzegiem), raport syntezy.
- *Ryzyko:* brzeg obrazu i opóźnienie potoku; porównuj obrazy z przesunięciem, nie „na oko”.

**C3. Filtr dla mikrofonu PDM: CIC, czyli filtr bez mnożeń** · ★★ · S

- *Co robisz:* mikrofon cyfrowy PDM daje strumień 1-bitowy z częstotliwością ok. 3 MHz; filtr CIC (cascaded integrator–comb) zamienia go na próbki 16-bitowe 48 kHz tylko dodawaniem i odejmowaniem. Piszesz CIC w Verilogu, podajesz strumień PDM wygenerowany w Pythonie z pliku WAV i odsłuchujesz wynik.
- *Na start:* skrypt generujący PDM z WAV (modulator sigma-delta w Pythonie), model referencyjny CIC w NumPy, nagranie testowe.
- *Pomiar:* stosunek sygnału do szumu (SNR) wyniku dla 2–3 konfiguracji (rząd filtru, współczynnik decymacji); LUT i przerzutniki; próbek wejściowych na takt.
- *Poziom podstawowy:* CIC 3. rzędu zgodny z modelem NumPy, plik WAV, który da się odsłuchać.
- *Ryzyko:* szerokości bitowe rejestrów rosną z rzędem i decymacją; policz je z wzoru, zanim napiszesz kod.

**C4. Warstwa sieci: ile MAC-ów naraz, i tablica systoliczna** · ★★ (poziom pełny ★★★) · S (+F)

- *Co robisz:* na lab 4 masz dwa skrajne punkty: jeden MAC (sekwencyjnie) i wszystkie naraz (równolegle). Piszesz jeden moduł warstwy 64→32 z parametrem P = liczba MAC-ów pracujących równocześnie (1, 2, 4, 8, 16, 32) i rysujesz całą krzywą między skrajnościami. Na poziomie pełnym dokładasz małą tablicę systoliczną (MAC-i ułożone w siatkę, dane przechodzą od jednego do sąsiedniego co takt; tak zbudowane są TPU).
- *Na start:* moduł z lab 4 (obie wersje), testy cocotb. Same dwie wersje z lab 4 nie są częścią projektu.
- *Pomiar:* LUT/DSP/Fmax i takty na cyfrę dla każdego P; przepustowość = Fmax / takty; wykres zasoby–przepustowość; od którego P na iCE40UP5K (8 bloków DSP) mnożenia trafiają do zwykłej logiki i co to robi z Fmax.
- *Poziom podstawowy:* moduł z parametrem P zgodny z modelem dla co najmniej 4 wartości P, raport dla każdej, wykres.
- *Ryzyko:* tablica systoliczna to najtrudniejszy kod w tej liście; bez testu na 2×2 nie ruszaj 4×4.

**C5. Generator sprzętu z NumPy: szerokość bitów a dokładność i zasoby** · ★★ · S

- *Co robisz:* na lab 4 przemiatasz jedną szerokość bitową dla całej warstwy. Tu piszesz skrypt w Pythonie, który z wag NumPy generuje Verilog **całej sieci** (obie warstwy), z osobną szerokością dla wag i dla aktywacji w każdej warstwie, uruchamia test i syntezę i szuka konfiguracji najtańszych przy danej dokładności (front Pareto: zbiór konfiguracji, z których żadnej nie da się poprawić w jednym kryterium bez pogorszenia drugiego). Mały „hls4ml własnej roboty”.
- *Na start:* moduł z lab 4 z parametrami, skrypt przemiatania z lab 4. Krzywe z lab 4 są punktem odniesienia, nie częścią projektu.
- *Pomiar:* dokładność na 200 cyfrach i LUT/DSP dla co najmniej 12 konfiguracji; front Pareto; która warstwa i który rodzaj liczb (wagi czy aktywacje) jest wrażliwszy na obcięcie bitów.
- *Poziom podstawowy:* generator dla dwóch warstw z osobnymi szerokościami wag i aktywacji, 9 konfiguracji, wykres dokładność–zasoby z zaznaczonym frontem.
- *Ryzyko:* Yosys dla iCE40 liczy DSP inaczej niż Gowin EDA; porównuj w obrębie jednego narzędzia. Synteza dwunastu konfiguracji to kilka minut, nie godzin; jeśli trwa dłużej, coś jest nie tak w skrypcie.

**C6. Funkcja aktywacji w sprzęcie** · ★ · S

- *Co robisz:* ReLU jest darmowe; sigmoida i tanh nie. Implementujesz sigmoidę trzema sposobami (tablica w BRAM, aproksymacja odcinkowo-liniowa, „hard sigmoid”) i sprawdzasz, ile kosztują i jak wpływają na dokładność sieci, w której ReLU zamieniono na sigmoidę (wagi do takiej sieci dostajesz).
- *Na start:* wagi sieci z sigmoidą, model NumPy, moduł z lab 4.
- *Pomiar:* LUT/BRAM trzech wersji; błąd aproksymacji (maks. i średni); dokładność sieci z każdą wersją.
- *Poziom podstawowy:* dwie wersje, raport, dokładność.
- *Ryzyko:* niewielkie; temat na zespół, który chce bezpiecznie przejść przez cały potok od pomysłu do raportu.

**C7. Ten sam układ na małej i dużej płytce: IceBreaker a Tang Mega** · ★★ · S + F

- *Co robisz:* moduł z lab 4 (albo z C2) syntetyzujesz dla iCE40UP5K (Yosys/nextpnr) i dla GW5AST (Gowin EDA Education) i porównujesz raporty: LUT, DSP, Fmax, czas syntezy. Potem zwiększasz równoległość (np. 2, 4, 8 kopii warstwy) i sprawdzasz, gdzie każda płytka się kończy.
- *Na start:* moduł z lab 4, projekt szkieletowy Gowin EDA z przypisaniem pinów.
- *Pomiar:* zasoby i Fmax w funkcji liczby kopii, na obu układach; przepustowość (cyfr/s) na obu; cena płytki na cyfrę/s.
- *Poziom podstawowy:* ten sam moduł na obu układach z raportami i jedną tabelą.
- *Ryzyko:* instalacja Gowin EDA Education (ok. 1 GB; Windows, Linux, a od wersji 1.9.10.03 także macOS). Wgranie na Tang Mega tylko na stanowisku.

**C8. Sieć na płytce od komputera do odpowiedzi: gdzie naprawdę idzie czas** · ★★ · S + F

- *Co robisz:* na lab 4 Twój moduł w uprzęży rozpoznaje cyfry przysłane przez port szeregowy i wychodzi, że samo liczenie trwa mikrosekundy, a cała odpowiedź milisekundy. Tu rozkładasz ten czas na składniki i skracasz go po kolei: (1) dokładasz do układu licznik taktów, który razem z wynikiem odsyła, ile trwało samo liczenie; (2) podnosisz szybkość portu; (3) wysyłasz wiele cyfr jedna za drugą, bez czekania na odpowiedź, więc układ liczy cyfrę, kiedy przychodzi następna (przepustowość rośnie, choć opóźnienie jednej cyfry nie maleje); (4) sprawdzasz, ile dokłada układ USB i jego sterownik po stronie komputera. Przed pomiarem układasz model: czas = opóźnienie USB + bajty × 10 / szybkość portu + takty / częstotliwość zegara.
- *Na start:* uprząż z lab 4 ze źródłami (odbiornik i nadajnik portu szeregowego w Verilogu, skrypt w Pythonie z biblioteką pyserial), Twój moduł z lab 4, model portu szeregowego do symulacji w cocotb. Pomiar z lab 4 (jedna cyfra przy 115 200 bodach) jest punktem wyjścia, nie częścią projektu.
- *Pomiar:* czas od wysłania do odpowiedzi (mediana i rozrzut z co najmniej 1000 cyfr) dla 3 szybkości portu i serii po 1, 10 i 100 cyfr; takty z licznika w układzie; cyfr na sekundę; zestawienie z wierszami GPU (wsad 1 i duży wsad) i ESP32 z tablicy wyników; jaka musiałaby być szybkość połączenia, żeby wąskim gardłem stało się liczenie.
- *Poziom podstawowy:* licznik taktów w układzie, dwie szybkości portu, serie po 1 i 100 cyfr, pomiar na płytce i porównanie z modelem (zgodność albo wyjaśniona rozbieżność).
- *Ryzyko:* to jedyny temat C, w którym pomiar na płytce należy do poziomu podstawowego: potrzebujesz co najmniej dwóch terminów przy stanowisku (konsultacje), a w domu przygotowujesz wszystko w symulacji. Przy wyższej szybkości odbiornik w układzie ma mniej taktów zegara na jeden bit, więc zacznij od symulacji. Jeśli wszystkie czasy wychodzą bliskie kilkunastu milisekund niezależnie od szybkości portu, to układ USB na płytce (FTDI) i jego sterownik wstrzymują małe odpowiedzi (latency timer, zwykle domyślnie 16 ms); da się to zmienić w ustawieniach sterownika, a zmierzenie tego efektu jest jednym z wyników.

### D. Mikrokontroler ESP32-S3

Zespoły z tematów D dostają płytkę ESP32-S3, źródła oprogramowania z lab 5 i instrukcję instalacji ESP-IDF (z numerem wersji) w tygodniu po deklaracji, do 7.12; na swój lab 5 przynoszą wypożyczoną płytkę. Możesz też budować w Arduino/PlatformIO; wybór narzędzia uzasadniasz w karcie wyniku. Mierniki USB są na zajęciach i konsultacjach; do domu tylko w miarę dostępności.

**D1. Sieć od cyfr na ESP32-S3 na baterii: ile wytrzyma przy jednym rozpoznaniu na sekundę** · ★★ · E

- *Co robisz:* na lab 5 mierzysz energię jednej inferencji (int8, ESP-NN, trzy zegary). Ale urządzenie na baterii przez większość czasu nic nie liczy. Tu odpowiadasz na pytanie: ile energii na dobę zużywa układ, który rozpoznaje jedną cyfrę na sekundę, i co daje między inferencjami obniżenie zegara albo uśpienie (light sleep: procesor stoi, pamięć zostaje, budzi go licznik).
- *Na start:* oprogramowanie z lab 5 ze źródłami. Pomiary z lab 5 są punktem wyjścia, nie częścią projektu.
- *Pomiar:* średnia moc w trzech trybach (ciągłe liczenie, 1/s z bezczynnością, 1/s z uśpieniem); energia na dobę dla płytki (zmierzona) i dla samego układu (oszacowana z karty katalogowej); porównanie: ile dni na typowym akumulatorze 18650 (ok. 10 Wh) i ile z tego zjada sama płytka.
- *Poziom podstawowy:* dwa tryby (ciągły i 1/s z bezczynnością albo uśpieniem), średnia moc z odjęciem prądu płytki w spoczynku, energia na dobę.
- *Ryzyko:* miernik USB mierzy całą płytkę (diody, układ USB, stabilizator); prąd samego układu w uśpieniu (ułamek mA) będzie niewidoczny na tle płytki, i to jest jeden z wniosków. Jeśli płytka łączy się z komputerem przez USB wbudowane w ESP32-S3 (bez osobnego układu konwertera), w uśpieniu port się rozłącza i wyników nie wypiszesz w trakcie; zbieraj je w pamięci i wypisuj po przebudzeniu.

**D2. Preprocessing dźwięku na mikrokontrolerze: FFT i cechy MFCC** · ★★ · E

- *Co robisz:* liczysz cechy dźwięku, z których korzystają sieci rozpoznające mowę: okno, widmo (FFT), filtry melowe (sumy ważone pasm widma, gęstsze dla niskich częstotliwości, jak w ludzkim uchu) i MFCC. Robisz to na nagranym sygnale (z pamięci flash, bez mikrofonu) w czystym C i z biblioteką ESP-DSP, która ma zoptymalizowane pod ESP32-S3 FFT (także na liczbach 16-bitowych), okna i transformatę DCT; filtry melowe piszesz sam (to iloczyny skalarne, więc znów MAC). Porównujesz koszt preprocessingu z kosztem sieci z lab 5: które ogniwo potoku zużywa więcej czasu i energii.
- *Na start:* nagrania testowe, referencyjne MFCC z Pythona (librosa), szkielet projektu.
- *Pomiar:* ms i µJ na ramkę (okno 30 ms) dla obu wersji; zgodność z referencją; udział preprocessingu w całym potoku.
- *Poziom podstawowy:* FFT w obu wersjach, pomiar, zgodność.
- *Ryzyko:* ESP-DSP w wersji float a int16 daje różne wyniki; ustal, co porównujesz.

**D3. Słowo wybudzające (keyword spotting) z mikrofonem i bilansem energii** · ★★★ · E (płytka z mikrofonem)

- *Co robisz:* uruchamiasz gotowy model rozpoznawania kilku słów (TensorFlow Lite Micro, przykład *micro_speech*) na ESP32-S3 z mikrofonem I2S, a potem odpowiadasz na pytanie: ile energii dziennie kosztuje ciągłe słuchanie i jak to zmienia próbkowanie co N ms albo detekcja głośności przed siecią (kaskada).
- *Na start:* płytka z mikrofonem (liczba ograniczona, ustal przy deklaracji), projekt przykładowy, instrukcja.
- *Pomiar:* opóźnienie od słowa do decyzji; moc ciągła z mikrofonem; moc z kaskadą; skuteczność na 20 nagraniach.
- *Poziom podstawowy:* działający przykład z pomiarem mocy; kaskada jako poziom pełny.
- *Ryzyko:* przykład trzeba dopasować do mikrofonu i jego połączeń, a budowanie w ESP-IDF wymaga cierpliwości do narzędzi; zainstaluj dokładnie wersję z instrukcji. Moc ciągłego słuchania jest dobrze mierzalna miernikiem USB; zysk z kaskady tylko wtedy, gdy procesor w przerwach śpi albo zwalnia zegar.

**D4. Kaskada na jednym układzie: mały detektor budzi dużą sieć** · ★★ · E

- *Co robisz:* na danych syntetycznych (strumień z pamięci flash: 95 % „nic”, 5 % zdarzeń) porównujesz: (a) duża sieć liczy wszystko, (b) prosty próg albo mała sieć odrzuca „nic”, duża sieć budzi się na zdarzenie, a w przerwach procesor zwalnia zegar albo zasypia. Bez tego ostatniego kaskada nic nie oszczędza: procesor, który nie liczy, ale nie śpi, pobiera prawie tyle samo.
- *Na start:* oprogramowanie z lab 5, generator strumienia.
- *Pomiar:* czas każdego etapu (licznik `esp_timer`), moc w stanach „liczy” i „czeka” z miernika, z tego energia na próbkę (oszacowana) i średnia moc zmierzona na długim przebiegu; dla 4 częstości zdarzeń w obu wariantach; opóźnienie decyzji; punkt, w którym kaskada przestaje się opłacać.
- *Poziom podstawowy:* oba warianty działają, energia z czasów i mocy dla dwóch częstości.
- *Ryzyko:* miernik USB odczytuje co ok. sekundę, a sieć liczy się w mikrosekundach, więc średnią moc zmierzysz tylko na przebiegach trwających minuty; dlatego energia na próbkę jest liczona z czasów.

**D5. FPGA filtruje, mikrokontroler klasyfikuje: potok na LilyGO T-FPGA** · ★★★ · E + S (jedna płytka na grupę)

- *Co robisz:* na płytce z ESP32-S3 i małym FPGA (GW1NSR-4C) FPGA realizuje filtr (np. FIR z lab 4 albo CIC z C3), a ESP32 odbiera wynik i uruchamia sieć. Mierzysz opóźnienie całego potoku i porównujesz z wersją „wszystko na ESP32”.
- *Na start:* przykłady producenta (FPGA w Gowin EDA, ESP32 w Arduino; wymiana danych przez I2C albo SPI), moduł filtru, oprogramowanie z lab 5. FPGA wgrywa się przez osobne złącze USB-C opisane „FPGA” z Gowin EDA Education, która obsługuje dokładnie ten układ.
- *Pomiar:* opóźnienie i energia potoku w obu wariantach.
- *Poziom podstawowy:* FPGA i ESP32 wymieniają dane (choćby licznik) i da się to zmierzyć; filtr w FPGA jako poziom pełny.
- *Ryzyko:* wysokie. Między układami jest tylko kilka linii, dokumentacja producenta jest skąpa, a płytka nie była jeszcze używana w kursie. Zespół, który to podejmuje, dostaje punkty za udokumentowaną drogę także wtedy, gdy potok nie ruszy.

### E. Porównania i analiza (z własnym pomiarem)

**E1. Tablica wyników kursu: co naprawdę ogranicza każdą platformę** · ★★ · L

- *Co robisz:* bierzesz tablicę wyników wszystkich grup (CPU Python, C++, GPU, FPGA, ESP32). Dla CPU i GPU rysujesz roofline z punktami zespołów; dla FPGA i ESP32, gdzie roofline nie pasuje (FPGA nie ma „szczytu” niezależnego od tego, co zbudujesz), porównujesz opóźnienie przy jednej cyfrze i energię na cyfrę. Wyjaśniasz wartości odstające (wiersze „nie do uwierzenia”) i pokazujesz, które wyniki ogranicza pamięć, które arytmetyka, a które narzut (uruchomienie kernela, transfer, port szeregowy), którego roofline w ogóle nie pokazuje.
- *Na start:* eksport tablicy (po lab 5), skrypt `wykres_grupy.py` z lab 2.
- *Własny pomiar:* co najmniej dwa wiersze, które sam dołożysz, żeby sprawdzić hipotezę o odstającym wyniku (np. powtórzyć pomiar innego zespołu na własnym sprzęcie albo zmierzyć narzut osobno).
- *Działa i jest sprawdzone* oznacza tu: skrypt odtwarza wszystkie wykresy z surowego eksportu, sprawdza jednostki i odrzuca wiersze niespójne z podaniem powodu.
- *Poziom podstawowy:* trzy platformy, dwa wyjaśnione przypadki odstające, jeden z nich sprawdzony własnym pomiarem.
- *Ryzyko:* zależysz od danych innych zespołów; wiersze z lab 5 grupy 3 pojawią się dopiero w styczniu, więc grupy 1–2 pracują na danych do lab 5 włącznie bez grupy 3.

**E2. Energia na token: pomiar małego modelu a dane o dużych** · ★★ · C

- *Co robisz:* mierzysz energię na token dla małego modelu językowego na T4 w Colab (moc z `nvidia-smi`, tokeny/s) dla 2–3 rozmiarów i co najmniej dwóch wsadów (jedno zapytanie naraz i kilka równolegle). Pytanie główne: ile razy taniej jest na token, gdy karta obsługuje wiele zapytań naraz, i dlaczego (W3: model językowy przy jednym zapytaniu to „wsad 1”). Na koniec zestawiasz rząd wielkości z opublikowanymi danymi o energii na zapytanie dużych modeli, wypisując, czym różnią się warunki (sprzęt, wsad, długość odpowiedzi); bez wyciągania wniosków o dużych modelach z pomiaru małego.
- *Na start:* notatnik uruchamiający model (transformers lub llama.cpp z CUDA), lista źródeł.
- *Pomiar:* J na token dla 4–6 konfiguracji; wykres energia na token–wsad; porównanie z literaturą z podanym źródłem przy każdej liczbie.
- *Poziom podstawowy:* dwa modele, dwa wsady, porównanie z dwoma źródłami.
- *Ryzyko:* `nvidia-smi` w Colab odczytuje moc co ok. 1 s; przebieg musi trwać dziesiątki sekund, żeby średnia miała sens.

**E3. Akcelerator w kieszeni: ta sama sieć na procesorze i GPU telefonu** · ★★ · L (telefon z Androidem)

- *Co robisz:* model (np. MobileNet i mały model dla MNIST, oba w wersji float i int8) uruchamiasz na własnym telefonie narzędziem pomiarowym LiteRT (dawniej TensorFlow Lite) z różnymi wykonawcami (delegate): procesor jednym i kilkoma wątkami (XNNPACK) oraz GPU telefonu. Porównujesz opóźnienie i przepustowość, i sprawdzasz, kiedy GPU telefonu przegrywa z procesorem (to samo pytanie co na lab 2, w kieszeni).
- *Na start:* instrukcja uruchomienia narzędzia pomiarowego przez `adb`, gotowe modele `.tflite`.
- *Pomiar:* ms na obraz dla 3 wykonawców i 2 modeli w dwóch precyzjach; rozrzut; temperatura i spadek wydajności przy długim przebiegu (telefon obniża zegar, kiedy się nagrzewa).
- *Poziom podstawowy:* procesor i GPU dla jednego modelu w dwóch precyzjach.
- *Ryzyko:* iPhone wymaga macOS i Xcode; temat dla zespołu z Androidem i trybem debugowania USB. **NPU telefonu nie jest częścią tematu:** dawna droga przez NNAPI jest od Androida 15 wycofana, a nowa (LiteRT z akceleratorem NPU) wymaga zbudowania własnej aplikacji na Androida; kto to umie, może to zrobić jako dodatek.

**E4. Co robi biblioteka: PyTorch, `torch.compile`, ONNX Runtime, TensorRT na jednym modelu** · ★★ · C

- *Co robisz:* jeden gotowy model z torchvision (np. ResNet-18) uruchamiasz czterema drogami i mierzysz, ile daje fuzja kerneli (połączenie kilku operacji w jeden kernel, bez zapisu wyników pośrednich do pamięci) i wybór biblioteki. Profilerem PyTorch sprawdzasz, ile kerneli uruchamia każda wersja i ile trwa każdy.
- *Na start:* model, notatnik z profilerem.
- *Pomiar:* obrazów na sekundę i µs na obraz (wsad 1 i 64) dla 4 wersji; liczba kerneli na inferencję; procent czasu w kopiowaniu i w uruchamianiu kerneli.
- *Poziom podstawowy:* PyTorch i `torch.compile`, liczba kerneli z profilera dla obu, pomiar dla dwóch wsadów; wyjaśnienie, skąd różnica.
- *Ryzyko:* TensorRT w Colab bywa niedostępny; ONNX Runtime z CUDA i trzy wersje wystarczą na poziom pełny, jeśli uczciwie to opiszesz.

## 5. Własny temat

Własny temat przyjmuję, jeśli spełnia cztery warunki:

1. jest w nim **sprzęt i jego wpływ na obliczenia** (GPU, FPGA, mikrokontroler z akceleracją, NPU, instrukcje SIMD, hierarchia pamięci), a nie tylko „szybszy algorytm na procesorze”;
2. jest **własny pomiar** z metodyką jak na laboratoriach i wiersz do tablicy;
3. da się go zrobić **bez sprzętu, którego nie da się wypożyczyć**, i bez narzędzi, których nie da się legalnie zainstalować za darmo;
4. ma zdefiniowany **poziom podstawowy**, który mieści się w 20 godzinach.

Zgłoś go na formularzu z tymi czterema punktami wypisanymi, **do 23.11**, żebym zdążył odpowiedzieć przed terminem deklaracji. Odpowiem na konsultacjach albo mailem w ciągu tygodnia.

**Czego nie proponować jako tematu:**

- przeglądu literatury bez własnego pomiaru (karta przedmiotu wymaga implementacji i analizy wydajności);
- projektu, którego głównym celem jest **wytrenowanie** sieci (to nie jest przedmiot kursu; wagi dostajesz albo bierzesz gotowe);
- projektu wymagającego **Vivado** (Artix 7) albo **ISE** (Spartan 6), chyba że zespół już ma te narzędzia zainstalowane i działające; instalacja Vivado to kilkadziesiąt GB i nie ma jej dla macOS;
- toru **kamera → FPGA → HDMI** na Tang Mega: to projekt na semestr, nie na 20 godzin, bez doświadczenia w HDL;
- syntezy wysokiego poziomu (HLS) i soft-procesorów na FPGA: poza zakresem kursu;
- pamięci podręcznej w Verilogu jako celu samego w sobie (patrz A2: symulator w Pythonie); jeśli bardzo chcesz, warunkiem jest porównanie z pamięcią jawną (scratchpad).

## 6. Narzędzia i licencje

| Narzędzie | Do czego | Koszt | Uwagi |
|---|---|---|---|
| OSS CAD Suite (Yosys, nextpnr, Icarus, Verilator, cocotb, GTKWave) | wszystkie tematy C, D5 | bezpłatne, bez licencji | zainstalowane przed lab 3; do C8 także pakiet Pythona `pyserial` |
| Gowin EDA Education Edition | Tang Mega 138K Dock, Tang Mega 60K, LilyGO T-FPGA (GW1NSR-4C) | bezpłatne, bez licencji | Windows, Linux, macOS (od 1.9.10.03) |
| Google Colab (T4) | tematy B, E2, E4, A4 | bezpłatne z limitem | Kaggle jako zapas |
| ESP-IDF / Arduino-ESP32 / PlatformIO | tematy D | bezpłatne | instrukcja z numerem wersji ESP-IDF dla zespołów D do 7.12; nie instaluj innej wersji |
| llama.cpp, PyTorch z torchvision, NVIDIA DALI, ONNX Runtime, LiteRT | A4, B4, B6, E2–E4 | bezpłatne | |
| Vivado, ISE | nie są potrzebne | | nie instaluj na potrzeby kursu |

## 7. Przed prezentacją: lista kontrolna

- [ ] Test względem referencji przechodzi i jest w repozytorium.
- [ ] Każdy pomiar: rozgrzewka, ≥ 5 powtórzeń, mediana i rozrzut (maks/mediana); w tematach C: liczba taktów sprawdzona rachunkiem i Fmax dla kilku ziaren.
- [ ] Schemat potoku z czasem każdego etapu.
- [ ] Przy każdej liczbie: **zmierzone** czy **oszacowane** i z czego.
- [ ] Wiadomo, co jest w zmierzonym czasie (z kopią czy bez, z synchronizacją, z uśpieniem).
- [ ] Jest **przewidywanie** zrobione przed pomiarem i jego porównanie z wynikiem.
- [ ] Wiersz w tablicy wyników.
- [ ] Trzy zdania o tym, co się nie udało.
- [ ] Slajdy: do 8, jeden wykres jako główny.

## 8. Słowniczek

Pojęcia, które pojawiają się w tematach, a których część nie znasz jeszcze z wykładów. W nawiasie: gdzie wracają w kursie.

| Pojęcie | W jednym zdaniu |
|---|---|
| **takt, częstotliwość zegara** | układ cyfrowy zmienia stan w rytm zegara; jeden takt przy 100 MHz trwa 10 ns, więc „takty na cyfrę × czas taktu” to czas rozpoznania jednej cyfry (W4) |
| **moc, energia** | moc (W, wat) to ile energii na sekundę; energia (J, dżul) = moc × czas; 1 W przez 1 µs to 1 µJ; „energia na cyfrę” = moc w trakcie liczenia × czas jednej cyfry (W1, lab 5) |
| **miernik USB** | przejściówka między zasilaczem a płytką, która pokazuje napięcie i prąd (A, amper); moc = napięcie × prąd; mierzy całą płytkę, nie sam układ (lab 5) |
| **uprząż** (harness) | przygotowany przez prowadzącego układ na stanowisku, który podaje Twojemu modułowi cyfry z komputera przez port szeregowy i odsyła wynik (lab 4) |
| **FFT** | szybki algorytm liczenia widma: z ciągu próbek dźwięku daje „ile jest w nim każdej częstotliwości” (W5) |
| **LUT** (look-up table) | najmniejszy element logiki w FPGA: mała tablica, która dla każdej kombinacji kilku bitów wejściowych zwraca zapisany bit; z tysięcy LUT-ów składa się układ (W4, lab 3) |
| **przerzutnik** (flip-flop) | element pamiętający jeden bit do następnego taktu zegara; z nich są rejestry (W4) |
| **blok DSP** | gotowy, szybki układ mnożący z sumatorem w FPGA; iCE40UP5K ma ich 8, Tang Mega ok. 300; nazwa pochodzi od procesorów sygnałowych (W4, lab 4) |
| **BRAM** (block RAM) | blok pamięci wewnątrz FPGA, kilka kilobitów każdy; tu trzyma się wagi i bufory linii (W4) |
| **Fmax** | najwyższa częstotliwość zegara, przy której układ działa poprawnie; ogranicza ją najdłuższa ścieżka sygnału między przerzutnikami, więc znana jest dopiero po rozmieszczeniu układu (W4) |
| **synteza, place and route** | synteza (Yosys) zamienia Verilog na LUT-y i przerzutniki; place and route (nextpnr) rozmieszcza je w układzie i łączy (lab 3) |
| **cocotb** | biblioteka Pythona do testowania układu w symulacji: podajesz dane, czytasz wyniki, porównujesz z NumPy (lab 3) |
| **stały przecinek** (fixed point) | liczba całkowita z umówioną pozycją przecinka, np. 8 bitów, z czego 4 po przecinku; tańsza w sprzęcie niż liczba zmiennoprzecinkowa (W4) |
| **kwantyzacja, PTQ** | zamiana wag i aktywacji z float na liczby kilkubitowe po wytrenowaniu sieci (post-training quantization), bez ponownego uczenia (W6) |
| **SIMD** | jedna instrukcja procesora liczy kilka liczb naraz, np. 8 mnożeń float w jednej instrukcji AVX (W2) |
| **roofline, intensywność arytmetyczna** | wykres, który mówi, czy program ogranicza pamięć, czy arytmetyka; intensywność = liczba operacji na bajt przesłany z pamięci (W2, W3) |
| **bufor wspólny** (shared memory) | mała, szybka pamięć bloku wątków GPU, którą program napełnia sam (W3) |
| **rdzenie tensorowe** (tensor cores) | jednostki GPU mnożące małe macierze w niższej precyzji (FP16, INT8) w jednym kroku (W3) |
| **PCIe** | magistrala między procesorem a kartą graficzną; w Colab ok. 4 GB/s, czyli dużo wolniej niż pamięć karty (W3, lab 2) |
| **im2col** | sposób zamiany splotu na mnożenie macierzy: każde okno obrazu zostaje rozpisane w kolumnę (W3) |
| **filtr FIR** | suma ważona ostatnich N próbek sygnału; ten sam rachunek co neuron bez funkcji aktywacji (W5, lab 4) |
| **bufor linii** (line buffer) | pamięć na ostatnie wiersze obrazu, dzięki której filtr 3×3 może pracować na strumieniu pikseli bez zapisywania całego obrazu (W5) |
| **PDM, modulacja sigma-delta** | sposób zapisu dźwięku jednym bitem z bardzo dużą częstotliwością: gęstość jedynek odpowiada głośności; tak działają tanie mikrofony cyfrowe (W5) |
| **decymacja, filtr CIC** | zmniejszenie liczby próbek na sekundę (np. 64 razy) z uśrednieniem; CIC robi to samymi dodawaniami i odejmowaniami (W5) |
| **SNR** (signal-to-noise ratio) | stosunek mocy sygnału do mocy szumu w decybelach; więcej = czyściej; +6 dB to mniej więcej jeden bit dokładności więcej |
| **I2S, I2C, SPI** | sposoby przesyłania danych między układami po kilku przewodach; I2S służy do dźwięku |
| **port szeregowy (UART), bod** (baud) | najprostszy sposób przesyłania danych bit po bicie jednym przewodem w każdą stronę; szybkość w bodach to bity na sekundę, a każdy bajt zajmuje 10 bitów (z bitami startu i stopu), więc przy 115 200 bodach jeden bajt trwa ok. 87 µs (lab 4) |
| **dekodowanie JPEG** | zamiana skompresowanego pliku zdjęcia na tablicę pikseli; zajmuje procesorowi rzędu milisekund na zdjęcie, czyli często więcej niż sama sieć na karcie (B6) |
| **NPU** | układ w telefonie albo laptopie przeznaczony tylko do obliczeń sieci neuronowych (W6) |
