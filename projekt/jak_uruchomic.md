# A4: jak uruchomić pomiar (llama.cpp, tokeny/s)

Pomiar: Qwen2.5-1.5B-Instruct (q4_0 i q8_0) w `llama-bench`, polecenie 512 tokenów (pp512), odpowiedź 128 tokenów (tg128), 5 powtórzeń. Wynik w tokenach na sekundę (średnia ± odchylenie standardowe). Karta wyniku: `karta_wyniku_A4.md`.

## Co jest w repozytorium

| Plik | Co to |
|---|---|
| `laptop1_cpu.csv`, `laptop1_gpu.csv` | laptop 1, seria 1 (surowe wyniki) |
| `laptop1_cpu_v2.csv`, `laptop1_gpu_v2.csv` | laptop 1, seria 2 (główna) |
| `laptop2_*.csv`, `t4_*.csv` | TODO: laptop 2 i Colab T4 |
| `llama_tablica.py` | zamienia CSV na wiersze do tablicy wyników |
| `karta_wyniku_A4.md` | karta wyniku (1 strona) |

## Wspólne dla wszystkich maszyn

- Ta sama wersja programu: **llama.cpp build b12380** (https://github.com/ggml-org/llama.cpp/releases/tag/b12380).
- Modele (pobierz do jednego folderu; na Windowsie `curl.exe`, na MacOS `curl`):
  ```
  curl.exe -L -o qwen2.5-1.5b-instruct-q4_0.gguf https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_0.gguf
  curl.exe -L -o qwen2.5-1.5b-instruct-q8_0.gguf https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q8_0.gguf
  ```
- Przed pomiarem: zasilacz podłączony, tryb wydajności, zamknięte inne programy, zapisany wolny RAM.
- Przerwa 3 minuty między pomiarami.

## Laptop 1: ASUS TUF A15 (Windows, Ryzen 5 4600H, GTX 1650 Ti)

1. Pobierz i rozpakuj do osobnych folderów (`cpu` i `cuda`, w folderze projektu), z strony wydania b12380:
   - `llama-b12380-bin-win-cpu-x64.zip` do folderu `cpu`,
   - `llama-b12380-bin-win-cuda-12.4-x64.zip` i `cudart-llama-bin-win-cuda-12.4-x64.zip` do **tego samego** folderu `cuda`.
2. Sprawdź kartę: `cd cuda`, potem `.\llama-bench.exe --list-devices` (ma być `CUDA0: GTX 1650 Ti`).
3. Zapisz wolny RAM (Menedżer zadań → Wydajność → Pamięć → „Dostępna”). Dla q8_0 na CPU potrzeba ponad 2 GB, u nas było 3,4 GB.
4. Pomiar CPU (z folderu `cpu`):
   ```
   .\llama-bench.exe -m ..\qwen2.5-1.5b-instruct-q4_0.gguf -m ..\qwen2.5-1.5b-instruct-q8_0.gguf -p 512 -n 128 -r 5 -ngl 0 -nopo 1 -o csv | Out-File -Encoding utf8 ..\laptop1_cpu.csv
   ```
5. Przerwa 2 minuty. Pomiar GPU (z folderu `cuda`):
   ```
   .\llama-bench.exe -m ..\qwen2.5-1.5b-instruct-q4_0.gguf -m ..\qwen2.5-1.5b-instruct-q8_0.gguf -p 512 -n 128 -r 5 -ngl 99 -o csv | Out-File -Encoding utf8 ..\laptop1_gpu.csv
   ```
6. Powtórz kroki 4 i 5 do plików `*_v2.csv` (sprawdzenie powtarzalności i throttlingu).
7. Kontrola: `Import-Csv laptop1_cpu.csv | Select-Object model_filename,model_size,n_threads,n_prompt,n_gen,avg_ts,stddev_ts | Format-Table` (4 wiersze na plik).

Uwagi: w Windows PowerShell 5.1 użyj `| Out-File -Encoding utf8` zamiast `>` (inaczej plik będzie w UTF-16). Komunikat o braku rdzeni tensorowych w GTX 1650 Ti jest normalny. Pierwszy test na zimnej karcie GPU może mieć duży rozrzut.

## Laptop 2: MacBook Air 2026 (macOS, Apple M5, 16 GB RAM)

1. Pobierz i rozpakuj do jednego folderu (`llama-b12380`, w folderze projektu), z strony wydania b12380:
   - `llama-b12380-bin-macos-arm64.tar.gz` (jeden plik obsługuje obliczenia na CPU oraz na GPU przez Metal).
2. Odblokuj i sprawdź kartę: `cd llama-b12380`, potem `xattr -dr com.apple.quarantine .` oraz `./llama-bench --list-devices` (ma być `MTL0: Apple M5`).
3. Zapisz wolny RAM (Monitor aktywności → Pamięć → „Pamięć fizyczna” minus „Pamięć użyta”). Dla q8_0 potrzeba ponad 2 GB, u nas było 7,28 GB (16,00 GB fizycznej, 8,72 GB użytej, Swap: 646,0 MB).
4. Pomiar CPU (z folderu `llama-b12380`):
```
./llama-bench -m qwen2.5-1.5b-instruct-q4_0.gguf -m qwen2.5-1.5b-instruct-q8_0.gguf -p 512 -n 128 -r 5 -ngl 0 -nopo 1 -o csv > laptop2_cpu.csv
```

5. Przerwa 3 minuty. Pomiar GPU (z folderu `llama-b12380`):
```
./llama-bench -m qwen2.5-1.5b-instruct-q4_0.gguf -m qwen2.5-1.5b-instruct-q8_0.gguf -p 512 -n 128 -r 5 -ngl 99 -o csv > laptop2_gpu.csv
```

6. Powtórz kroki 4 i 5 do plików `*_v2.csv` (sprawdzenie powtarzalności i throttlingu).
7. Kontrola: `python3 -c "import csv; r=list(csv.DictReader(open('laptop2_cpu.csv'))); print('\n'.join(str({k:x[k] for k in ['model_filename','model_size','n_threads','n_prompt','n_gen','avg_ts','stddev_ts']}) for x in r))"` (4 wiersze na plik).

Uwagi: MacBook Air nie ma wentylatora, więc 3-minutowa przerwa przed testem GPU zapobiega throttlingowi termicznemu.

## Colab T4

Środowisko wykonawcze → Zmień typ środowiska → T4 GPU. Komórka 1 (program w wersji z CUDA 12.8):
```python
!wget -q https://github.com/ggml-org/llama.cpp/releases/download/b12380/llama-b12380-bin-ubuntu-cuda-12.8-x64.tar.gz
!wget -q https://github.com/ggml-org/llama.cpp/releases/download/b12380/cudart-llama-b12380-bin-ubuntu-cuda-12.8-x64.tar.gz
!mkdir -p /content/llama && tar -xzf llama-b12380-bin-ubuntu-cuda-12.8-x64.tar.gz -C /content/llama && tar -xzf cudart-llama-b12380-bin-ubuntu-cuda-12.8-x64.tar.gz -C /content/llama
import glob, os
BIN = os.path.dirname(glob.glob("/content/llama/**/llama-bench", recursive=True)[0])
LIB = sorted({os.path.dirname(p) for p in glob.glob("/content/llama/**/*.so*", recursive=True)})
os.environ["LD_LIBRARY_PATH"] = ":".join(LIB + [os.environ.get("LD_LIBRARY_PATH", "")])
os.environ["CUDA_CACHE_MAXSIZE"] = str(4 * 2**30)
os.environ["PATH"] = BIN + ":" + os.environ["PATH"]
!llama-bench --list-devices
```
Ma się pokazać Tesla T4. Modele pobierz komendami `curl` z początku (w Colab z `!` na początku linii).

Pomiar (pierwszy przebieg wyrzuć: sterownik kompiluje kernele PTX przez kilka minut):
```
!llama-bench -m qwen2.5-1.5b-instruct-q4_0.gguf -m qwen2.5-1.5b-instruct-q8_0.gguf -p 512 -n 128 -r 5 -ngl 99 -o csv > t4_gpu.csv
```
Moc i energia na token: skrypt z `nvidia-smi` z instrukcji prowadzącego (`-n 1024 -r 5`, średnia mocy bez pierwszych 10% próbek); wynik to oszacowanie od góry, napisz to przy liczbie. Jeśli CUDA się nie uruchamia, zbuduj llama.cpp w Colab według tej samej instrukcji (`-DCMAKE_CUDA_ARCHITECTURES=75`). Zapisz też procesor Colaba (`!lscpu | head -20`).

## Wiersze do tablicy wyników

```
python llama_tablica.py laptop1_cpu_v2.csv --moc 45 --moc-skad O --sprzet "ASUS TUF A15, Ryzen 5 4600H"
python llama_tablica.py laptop1_gpu_v2.csv --moc 30 --moc-skad O --sprzet "ASUS TUF A15, GTX 1650 Ti"
```
Moc: laptopy oszacowana (O), T4 zmierzona (Z, `--moc-skad Z`). Jeśli `-r` było inne niż 5: `--powtorzen N`.
