# A4: lokalny model językowy, tokeny/s: przewidywanie i pomiar

Zespół: Hubert Wierzbicki, Maria Pichór

Stan: laptop 1 (Huberta) gotowy, laptop 2 (Marii) i Colab T4 do zrobienia

## Pytanie

Ile tokenów na sekundę daje model Qwen2.5-1.5B (q4_0 i q8_0) w llama.cpp na dwóch laptopach i GPU T4 i czy da się to przewidzieć z rozmiaru modelu i przepustowości pamięci?

## Metoda

- `llama-bench` (llama.cpp b12380), polecenie 512 tokenów, odpowiedź 128, 5 powtórzeń; wynik = średnia $\pm$ odchylenie stdandardowe. Kroki uruchomienia: `jak_uruchomic.md`.
- Maszyny: laptop 1 CPU/GPU (ASUS TUF A15, Ryzen 5 4600H, 1 kość DDR4-3200, GTX 1650 Ti), laptop 2 CPU/GPU (MacBook Air 2026, Apple M5 10-core CPU/GPU, 16 GB LPDDR5X zunifikowana 153 GB/s), Colab T4.
- Przewidywanie: tg ≈ przepustowość / rozmiar modelu, pp ≈ szczyt FLOP/s / (2 · 1,54·10⁹).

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
| Colab T4 | tg128 | ____ | ____ | ____ | ____ |
| Colab T4 | pp512 | ____ | ____ | ____ | ____ |

### Moc: 

Laptop 1: CPU 45W (O, https://www.techpowerup.com/cpu-specs/ryzen-5-4600h.c2283), GPU 30W (O, limit z nvidia-smi)

Laptop 2: Apple M5 ~15–22W łącznie dla CPU/GPU (O, limit termiczny obudowy bezwentylatorowej MacBook Air, https://www.apple.com/macbook-air/specs/)

T4:

## Wykres

TODO: jeden wykres, np. słupki tg128 (tok/s) przewidywanie vs pomiar dla każdej maszyny (osobno q4_0 i q8_0).

## Schemat potoku

```
plik .gguf na dysku -> wczytanie do RAM / VRAM (niewliczone, nie mierzyliśmy)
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

Najwolniejszy jest etap generowania (tg), bo każdy token wymaga przeczytania wszystkich wag z pamięci.

## Wnioski
