# A4: lokalny model językowy, tokeny/s: przewidywanie i pomiar

Zespół: Hubert Wierzbicki, Maria Pichór

## Pytanie

Ile tokenów na sekundę daje model Qwen2.5-1.5B (q4_0 i q8_0) w llama.cpp na dwóch laptopach i GPU T4 i czy da się to przewidzieć z rozmiaru modelu i przepustowości pamięci?

## Metoda

- `llama-bench` (llama.cpp b12380), polecenie 512 tokenów, odpowiedź 128, 5 powtórzeń; wynik = średnia $\pm$ odchylenie standardowe. Kroki uruchomienia: `jak_uruchomic.md`.
- Maszyny: laptop 1 CPU/GPU (ASUS TUF A15, Ryzen 5 4600H, 1 kość DDR4-3200, GTX 1650 Ti), laptop 2 CPU/GPU (MacBook Air 2026, Apple M5 10-core CPU/GPU, 16 GB LPDDR5X zunifikowana 153 GB/s), Colab T4.
- Przewidywanie: tg $\approx$ przepustowość / rozmiar modelu, pp $\approx$ szczyt FLOP/s / (2 · 1,54·10⁹).
- Wolny RAM: laptop 1 - 3,4GB; laptop 2 - 7,28 GB (16,00 GB fizycznej, 8,72 GB użytej, swap 646 MB); Colab T4 - 14 807 MiB wolnej pamięci GPU
- Warunki T4: Colab, Tesla T4 15 GB, sterownik 580.82.07, CUDA 13.0, program z CUDA 12.8, CPU Intel Xeon 2,0 GHz (2 wątki).
- Wyniki w tabeli to seria 2 (powtórka po przerwie, pliki `*_v2.csv`). Seria 1 (pliki bez `_v2`) daje dla laptopa 1 i T4 podobne wartości, ale z większym rozrzutem dla pp q4_0 na GPU (laptop 1: $\pm$ 69, T4: $\pm$ 603), dlatego główna jest seria 2.

## Ile danych czyta model na jeden token

Przyjmujemy rozmiar modelu z `llama-bench` (model_size): 1 060 276 736 B dla q4_0 i 1 888 581 632 B dla q8_0. Plik .gguf jest o 5 950 496 B większy (zawiera nagłówek i słownik, których przy generowaniu nie czytamy), więc rozmiaru pliku nie używamy. Ten model używa tej samej macierzy jako wejścia i wyjścia (zgodnie z kartą modelu), więc jest ona czytana w całości na każdy token. Dane kontekstu to ok. 0,3% modelu i dlatego bajty na token $\approx$ model_size

## Wyniki (tokeny/s). Przewidywania (O) = oszacowane, pomiary (Z) = zmierzone

| Maszyna | Test | q4_0 przewid. (O) | q4_0 pomiar (Z) | q8_0 przewid. (O) | q8_0 pomiar (Z) |
|---|---|---|---|---|---|
| Laptop 1 CPU | tg128 | 24 | 16,8 $\pm$ 0,02 | 13,5 | 9,6 $\pm$ 0,08 |
| Laptop 1 CPU | pp512 | 190 | 134 $\pm$ 6 | 190 | 107 $\pm$ 2 |
| Laptop 1 GPU | tg128 | 180 | 120,7 $\pm$ 0,1 | 100 | 78,7 $\pm$ 0,3 |
| Laptop 1 GPU | pp512 | 940 | 562 $\pm$ 2 | 940 | 565 $\pm$ 2 |
| Laptop 2 CPU | tg128 | 143 | 83,9 $\pm$ 0,10 | 81 | 49,0 $\pm$ 0,04 |
| Laptop 2 CPU | pp512 | 292 | 432,2 $\pm$ 2,26 | 292 | 409,0 $\pm$ 5,30 |
| Laptop 2 GPU | tg128 | 143 | 116,5 $\pm$ 0,63 | 81 | 74,0 $\pm$ 1,24 |
| Laptop 2 GPU | pp512 | 2110 | 3003,4 $\pm$ 9,95 | 2110 | 2831,2 $\pm$ 28,77 |
| Colab T4 | tg128 | 300 | 164,0 $\pm$ 0,3 | 170 | 105,6 $\pm$ 0,3 |
| Colab T4 | pp512 | 2600 | 5430 $\pm$ 39 | 2600 | 5399 $\pm$ 101 |

@TODO cos o tych sus wynikach na macu by trzeba dopisac gdzieś

### Moc

Laptop 1: CPU 45W (O, https://www.techpowerup.com/cpu-specs/ryzen-5-4600h.c2283), GPU 30W (O, limit z nvidia-smi)

Laptop 2: Apple M5 ~15–22W łącznie dla CPU/GPU (O, limit termiczny obudowy bezwentylatorowej MacBook Air, https://www.apple.com/macbook-air/specs/)

T4: 67,4 W dla q4_0 (0,425 J/token) i 66,4 W dla q8_0 (0,676 J/token) (Z, nvidia-smi, średnia z przebiegu -n 1024 -r 5 bez pierwszych 10% próbek, oszacowanie od góry). Średni zegar SM 988 MHz przy użyciu GPU 98% (Z, przebieg q8_0), przy maksymalnym boostcie 1590 MHz. Przewidywanie: ≤ 70 W, czyli ok. 0,23 J/token dla q4_0 i 0,41 J/token dla q8_0. https://nvidia.com/content/dam/en-zz/Solutions/Data-Center/tesla-t4/t4-tensor-core-product-brief.pdf

## Wykres

![Generowanie (tg128): przewidywanie vs pomiar](wykres_tg128.png)

Wykres pokazuje generowanie (tg128). Procent pod nazwą maszyny oznacza jaką część przewidywania stanowi pomiar. Skrypt: `wykres_tg128.py`.

## Schemat potoku

```
plik .gguf na dysku -> wczytanie do RAM / VRAM (nie jest mierzone)
  -> pp512: czytanie polecenia, 512 tokenów naraz
  -> tg128: generowanie, 128 tokenów po jednym   (najwolniejszy etap)
  -> avg_ts, stddev_ts -> CSV -> llama_tablica.py -> wiersz do tablicy
```

| Maszyna | pp512 q4_0 | tg128 q4_0 | pp512 q8_0 | tg128 q8_0 |
|---|---|---|---|---|
| Laptop 1 CPU | 3,8 s | 7,6 s | 4,8 s | 13,3 s |
| Laptop 1 GPU | 0,91 s | 1,06 s | 0,91 s | 1,63 s |
| Laptop 2 CPU | 1,18 s | 1,53 s | 1,25 s | 2,61 s |
| Laptop 2 GPU | 0,17 s | 1,10 s | 0,18 s | 1,73 s |
| Colab T4 | 0,09 s | 0,78 s | 0,09 s | 1,21 s |

Najwolniejszy jest etap generowania (tg), bo każdy token wymaga przeczytania wszystkich wag z pamięci.

## Wnioski

@TODO i jakies co jest niepewne czy cos, nie wiem

## Źródła liczb niezmierzonych

- Rozmiary modeli (1,07 i 1,89 GB), liczba parametrów, wzory: instrukcja `README_A4_llama_cpp.md` i W3 sekcja 4.3
- Karta modelu (osadzenia współdzielone, 1,54 mld parametrów, 28 warstw, 12 głowic Q i 2 KV): https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF
- Laptop 1, RAM 25,6 GB/s: Menedżer zadań i `Get-CimInstance Win32_PhysicalMemory` (1 kość, 3200 MT/s)
- Laptop 1, CPU: 6 rdzeni, 3,0 GHz, architektura Zen 2: https://www.techpowerup.com/cpu-specs/ryzen-5-4600h.c2283. AMD nie podaje FLOP/takt, więc 32 FLOP/takt w pojedynczej precyzji to wartość z opisu rdzenia Zen 2 w innym procesorze AMD: 2 jednostki FMA po 256 bitów i 16 FLOP/takt w podwójnej precyzji (https://people.montefiore.uliege.be/geuzaine/INFO0939/compenv/nic5), więc w pojedynczej jest dwa razy więcej
- Laptop 1, GTX 1650 Ti, 192 GB/s i ok. 3 TFLOP/s (przewidywanie liczone z 1,4 GHz, specyfikacja daje boost 1485 MHz, czyli 3,04 TFLOP/s): https://www.gpu-monkey.com/en/gpu_group-nvidia_geforce_gtx_1650_ti_mobile_laptop_gpu
- Moc laptopa 1: CPU 45 W https://www.techpowerup.com/cpu-specs/ryzen-5-4600h.c2283, GPU 30 W z `nvidia-smi` (pole Pwr:Cap)
- Laptop 2 wszystko @TODO
- T4 (256 bit, 320 GB/s, 70 W, boost 1590 MHz): https://nvidia.com/content/dam/en-zz/Solutions/Data-Center/tesla-t4/t4-tensor-core-product-brief.pdf ; 2560 rdzeni CUDA i 8,1 TFLOPS: https://nvidia.com/content/dam/en-zz/Solutions/Data-Center/tesla-t4/t4-tensor-core-datasheet.pdf
