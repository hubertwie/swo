# A4: lokalny model językowy w llama.cpp · instrukcja

**Sprzętowe wspomaganie obliczeń AI** · mini-projekt A4 (zespół MP+HW) · stan na 2.12.2026

Pytanie projektu: ile tokenów na sekundę daje mały model językowy na dwóch laptopach i na T4 w Colab, i czy da się to przewidzieć z rozmiaru modelu i przepustowości pamięci (W3, sekcja 4.3).

## 1. Jedna wersja programu wszędzie

Na wszystkich maszynach używaj **tej samej wersji llama.cpp: build b12380** (14.11.2026). Wydania pojawiają się kilka razy dziennie, a szybkość między wersjami potrafi się zmienić o kilkanaście procent; przy porównaniu maszyn różnica wersji byłaby dodatkową, niekontrolowaną zmienną. Numer wersji jest w wyniku `llama-bench` (kolumny `build_commit` i `build_number`): zapisz go w karcie wyniku.

Pliki są na stronie <https://github.com/ggml-org/llama.cpp/releases/tag/b12380>. Wybierz plik dla swojego systemu i tego, na czym ma liczyć model:

| System | Procesor (CPU) | Karta graficzna |
|---|---|---|
| Windows | `llama-b12380-bin-win-cpu-x64.zip` | NVIDIA: `llama-b12380-bin-win-cuda-12.4-x64.zip` **i** `cudart-llama-bin-win-cuda-12.4-x64.zip` (rozpakuj do tego samego katalogu); zintegrowana Intel/AMD: `llama-b12380-bin-win-vulkan-x64.zip` |
| macOS (Apple M) | `llama-b12380-bin-macos-arm64.tar.gz` (ten sam plik liczy na procesorze i na GPU przez Metal) | jak obok |
| Linux | `llama-b12380-bin-ubuntu-x64.tar.gz` | `llama-b12380-bin-ubuntu-vulkan-x64.tar.gz` |

Rozpakuj i w tym katalogu sprawdź: `llama-bench --list-devices` (Windows: `.\llama-bench.exe --list-devices`). Wypisze urządzenia, które widzi ta wersja (np. `CUDA0`, `Vulkan0`, `MTL0`). macOS może przy pierwszym uruchomieniu zablokować program z internetu: `xattr -dr com.apple.quarantine .` w rozpakowanym katalogu. Alternatywa na macOS to `brew install llama.cpp`, ale wtedy wersja będzie inna niż b12380: zapisz, jaka.

## 2. Model

Qwen2.5-1.5B-Instruct (1,54 mld parametrów) w formacie GGUF, z repozytorium autorów modelu: <https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF>. Dwie kwantyzacje:

| Plik | Rozmiar | Bitów na wagę (z grubsza) |
|---|---|---|
| `qwen2.5-1.5b-instruct-q4_0.gguf` | 1,07 GB | 4,5 (4 bity + skala na blok 32 wag) |
| `qwen2.5-1.5b-instruct-q8_0.gguf` | 1,89 GB | 8,5 |

Bierzemy `q4_0`, a nie popularniejsze `q4_k_m`, bo w `q4_0` każda waga ma ten sam format, więc rachunek „bajty na token” jest prosty. Rozmiar pliku jest większy niż 1,54 mld × 4,5 bita, bo część tensorów (m.in. osadzenia, embeddings) zostaje w wyższej precyzji: sprawdź, ile bajtów naprawdę czyta model na jeden token, i napisz w karcie wyniku, skąd to wiesz.

Pobranie (Windows PowerShell, macOS, Linux; w Colab z `!` na początku):

```
curl -L -o qwen2.5-1.5b-instruct-q4_0.gguf https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_0.gguf
curl -L -o qwen2.5-1.5b-instruct-q8_0.gguf https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q8_0.gguf
```

Szybki test, czy model działa: `llama-cli -m qwen2.5-1.5b-instruct-q4_0.gguf` otwiera rozmowę z modelem (wyjście: Ctrl+C). Zadaj jedno pytanie i sprawdź, czy odpowiedź ma sens; to nie jest pomiar.

## 3. Pomiar: `llama-bench`

```
llama-bench -m qwen2.5-1.5b-instruct-q4_0.gguf -m qwen2.5-1.5b-instruct-q8_0.gguf -p 512 -n 128 -r 5 -ngl 0 -nopo 1 -o csv > laptop1_cpu.csv
llama-bench -m qwen2.5-1.5b-instruct-q4_0.gguf -m qwen2.5-1.5b-instruct-q8_0.gguf -p 512 -n 128 -r 5 -ngl 99 -o csv > laptop1_gpu.csv
```

- Dwa testy: **pp512** (czytanie polecenia: 512 tokenów naraz) i **tg128** (generowanie: 128 tokenów, po jednym). Wynik w tokenach na sekundę (`avg_ts`) z odchyleniem standardowym z 5 powtórzeń (`stddev_ts`). To są Wasze ustalone długości polecenia i odpowiedzi (komentarz do deklaracji).
- `llama-bench` robi rozgrzewkę i **nie wlicza** wczytania modelu, zamiany tekstu na tokeny ani wyboru tokenu (sampling).
- `-ngl 0 -nopo 1`: wszystko na procesorze (bez `-nopo 1` wersja z obsługą karty może i tak wysłać na nią duże mnożenia przy czytaniu polecenia). `-ngl 99`: wszystkie warstwy na karcie graficznej (CUDA, Vulkan, Metal). Na Macu oba warianty to dwie różne „maszyny” z tą samą pamięcią: porównajcie je. Kolumna `backends` w wyniku mówi, czego użyto.
- Liczba wątków (`-t`) ma wartość domyślną zależną od systemu; jest w kolumnie `n_threads`. Dla chętnych: `-t 1,2,4,8` pokazuje, od ilu wątków generowanie przestaje przyspieszać, i to jest dobry argument, że ogranicza pamięć, a nie arytmetyka.
- Warunki pomiaru zapisz: zasilacz podłączony, tryb wydajności, zamknięte inne programy, ile wolnej pamięci RAM przed uruchomieniem (Windows: Menedżer zadań; macOS: Monitor aktywności; Linux: `free -h`). Jeśli system zaczyna korzystać z dysku (swap), wynik nie mierzy już modelu.

## 4. Colab z T4

Nowy notatnik, *Środowisko wykonawcze → Zmień typ środowiska → T4 GPU*. Sterownik w Colab obsługuje CUDA do 13.0 (sprawdź: `!nvidia-smi`, prawy górny róg), więc bierzemy wersję programu skompilowaną z CUDA 12.8: kernele dla T4 są w niej w postaci pośredniej (PTX), a tę sterownik umie skompilować tylko z wersji CUDA nie nowszej niż jego własna.

```python
!wget -q https://github.com/ggml-org/llama.cpp/releases/download/b12380/llama-b12380-bin-ubuntu-cuda-12.8-x64.tar.gz
!wget -q https://github.com/ggml-org/llama.cpp/releases/download/b12380/cudart-llama-b12380-bin-ubuntu-cuda-12.8-x64.tar.gz
!mkdir -p /content/llama && tar -xzf llama-b12380-bin-ubuntu-cuda-12.8-x64.tar.gz -C /content/llama && tar -xzf cudart-llama-b12380-bin-ubuntu-cuda-12.8-x64.tar.gz -C /content/llama
import glob, os
BIN = os.path.dirname(glob.glob("/content/llama/**/llama-bench", recursive=True)[0])
LIB = sorted({os.path.dirname(p) for p in glob.glob("/content/llama/**/*.so*", recursive=True)})
os.environ["LD_LIBRARY_PATH"] = ":".join(LIB + [os.environ.get("LD_LIBRARY_PATH", "")])
os.environ["CUDA_CACHE_MAXSIZE"] = str(4 * 2**30)       # pamięć skompilowanych kerneli (patrz niżej)
os.environ["PATH"] = BIN + ":" + os.environ["PATH"]
!llama-bench --list-devices
```

Ma się pojawić urządzenie CUDA z nazwą Tesla T4. Wersja z wydania zawiera kernele dla T4 w postaci pośredniej (PTX), którą sterownik kompiluje przy pierwszym uruchomieniu: **pierwszy pomiar może zacząć się dopiero po kilku minutach**, kolejne już normalnie. Ten pierwszy przebieg wyrzuć.

Jeśli `--list-devices` nie pokazuje CUDA albo program kończy się błędem o PTX lub sterowniku, zbuduj llama.cpp w Colab (ok. 10–20 minut; tylko dla T4, czyli architektury 7.5):

```python
!git clone --depth 1 --branch b12380 https://github.com/ggml-org/llama.cpp /content/llama-src
!cmake -S /content/llama-src -B /content/llama-src/build -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES=75 -DLLAMA_CURL=OFF
!cmake --build /content/llama-src/build --config Release -j 4 --target llama-bench llama-cli
os.environ["PATH"] = "/content/llama-src/build/bin:" + os.environ["PATH"]
```

Zbudowany katalog `build/bin` skopiuj na Dysk Google, żeby w następnej sesji nie budować od nowa. Pomiar jak na laptopie, z `-ngl 99`. Zapisz też, jaki procesor dostała maszyna Colab (`!lscpu | head -20`), jeśli mierzysz w Colab także `-ngl 0`.

**Moc i energia na token** (T4): `nvidia-smi` odświeża moc mniej więcej co sekundę, więc przebieg musi trwać kilkadziesiąt sekund (dłuższe generowanie, np. `-n 1024 -r 5`):

```python
import subprocess, time, csv, io, statistics
smi = subprocess.Popen(["nvidia-smi", "--query-gpu=power.draw,clocks.sm,utilization.gpu", "--format=csv,noheader,nounits", "-lms", "200"], stdout=subprocess.PIPE, text=True)
t0 = time.time()
wynik = subprocess.run(["llama-bench", "-m", "qwen2.5-1.5b-instruct-q4_0.gguf", "-p", "0", "-n", "1024", "-r", "5", "-ngl", "99", "-o", "csv"], capture_output=True, text=True)
t1 = time.time(); smi.terminate()
probki = [list(map(float, l.split(","))) for l in smi.stdout.read().strip().splitlines()]
moc = statistics.mean(p[0] for p in probki[len(probki) // 10:])     # bez pierwszych 10 % (wczytanie modelu)
ts = float(next(csv.DictReader(io.StringIO(wynik.stdout)))["avg_ts"])
print(f"{t1 - t0:.0f} s, {len(probki)} próbek: moc {moc:.1f} W, {ts:.1f} tokenów/s, {moc / ts:.3f} J/token")
```

Średnia obejmuje cały przebieg z przerwami między powtórzeniami, więc to oszacowanie od góry; napisz to przy liczbie. Na laptopach moc karty bywa niedostępna (`[N/A]`): wtedy moc oszacowana z dokumentacji (oznaczenie O) albo pominięta.

## 5. Przewidywanie (przed pomiarem!)

Z W3 (sekcja 4.3): przy generowaniu każdy token wymaga przeczytania wszystkich wag z pamięci, więc

- **tg** (generowanie): tokeny/s ≲ przepustowość pamięci [B/s] / bajty wag czytane na token;
- **pp** (polecenie): 512 tokenów korzysta z tych samych wag naraz, więc ogranicza raczej arytmetyka: ok. 2 · liczba parametrów działań na token, czyli tokeny/s ≲ szczyt [FLOP/s] / (2 · 1,54·10⁹).

Przepustowość pamięci laptopa weź ze specyfikacji (typ pamięci i liczba kanałów, np. LPDDR5-6400 w dwóch kanałach 64-bitowych), T4 z karty katalogowej NVIDIA; zawsze ze źródłem. Przewidywanie zapisz w karcie wyniku **przed** pomiarem, a potem porównaj: ile procent teoretycznej przepustowości osiągnął każdy wariant i dlaczego Q8_0 nie jest dokładnie dwa razy wolniejszy niż Q4_0 (albo jest).

## 6. Wiersze do tablicy

`python llama_tablica.py laptop1_cpu.csv` wypisuje dla każdego testu pola do zakładki „Dane”, z przecinkiem dziesiętnym. Jednostką przepustowości są tokeny na sekundę (napisz to w polu „jak zmierzono”); opóźnienie to przy generowaniu czas jednego tokenu (1 / tokeny na sekundę), a przy czytaniu polecenia czas całego polecenia (512 / tokeny na sekundę), w µs. Moc i jej źródło dopisujesz ręcznie albo podajesz `--moc 62,5 --moc-skad Z`. Plik CSV z `llama-bench` nie zapisuje liczby powtórzeń: jeśli mierzysz z inną wartością niż `-r 5`, podaj ją (`--powtorzen 10`).

Zasada z laboratoriów: każdą liczbę i każdy fragment kodu, także z modelu językowego, musisz umieć wyjaśnić.
