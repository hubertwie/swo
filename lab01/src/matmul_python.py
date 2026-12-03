"""
Sprzetowe wspomaganie obliczen AI -- Lab 1, czesc B: drabina wydajnosci (Python)

Dwa szczeble:
  1. czysty Python  -- trzy zagniezdzone petle na listach,
  2. NumPy          -- jedna linijka, pod spodem biblioteka BLAS.

Uruchomienie:
    python matmul_python.py --watki 1       # NumPy na jednym watku (uczciwe porownanie
                                            #  z jednowatkowym C++)  <-- to jest Twoje "100%"
    python matmul_python.py                 # NumPy na wszystkich watkach
    python matmul_python.py --n-numpy 2048  # inny rozmiar dla NumPy

Wspolna miara: GFLOPS = 2*N^3 / czas / 1e9
(mnozenie macierzy N x N to N^3 mnozen i N^3 dodawan).
"""
import argparse
import os
import statistics
import sys
import time

p = argparse.ArgumentParser()
p.add_argument("--n-python", type=int, default=256, help="rozmiar dla czystego Pythona")
p.add_argument("--n-numpy", type=int, default=1024, help="rozmiar dla NumPy")
p.add_argument("--watki", type=int, default=0, help="liczba watkow BLAS (0 = domyslnie wszystkie)")
p.add_argument("--powtorzenia", type=int, default=5)
args = p.parse_args()

# Liczbe watkow biblioteki BLAS trzeba ustawic PRZED zaimportowaniem NumPy.
if args.watki > 0:
    for zmienna in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS",
                    "VECLIB_MAXIMUM_THREADS", "BLIS_NUM_THREADS"):
        os.environ[zmienna] = str(args.watki)

import numpy as np  # noqa: E402  (celowo po ustawieniu zmiennych)


def gflops(n: int, t: float) -> float:
    return 2.0 * n**3 / t / 1e9


def zmierz(f, powtorzenia: int):
    """Jeden przebieg rozgrzewkowy + mediana z `powtorzenia` pomiarow."""
    f()
    czasy = []
    for _ in range(powtorzenia):
        t0 = time.perf_counter()
        wynik = f()
        czasy.append(time.perf_counter() - t0)
    return statistics.median(czasy), min(czasy), wynik


def mnoz_python(A, B, n):
    """Szczebel 1: mnozenie z definicji, listy list, zero bibliotek."""
    C = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            s = 0.0
            for k in range(n):
                s += A[i][k] * B[k][j]
            C[i][j] = s
    return C


print(f"Python {sys.version.split()[0]}, NumPy {np.__version__}, "
      f"watki BLAS: {'domyslnie' if args.watki == 0 else args.watki}, rdzeni: {os.cpu_count()}")

# --- Szczebel 1: czysty Python -------------------------------------------------
n = args.n_python
rng = np.random.default_rng(1)
A_np, B_np = rng.uniform(-1, 1, (n, n)), rng.uniform(-1, 1, (n, n))
A, B = A_np.tolist(), B_np.tolist()
med, mn, C = zmierz(lambda: mnoz_python(A, B, n), max(1, args.powtorzenia // 2))
blad = float(np.max(np.abs(np.array(C) - A_np @ B_np)))
print(f"czysty Python  N={n:5d}  mediana={med:9.4f} s  min={mn:9.4f} s  "
      f"{gflops(n, med):8.4f} GFLOPS  max|roznica|={blad:.1e}")
print(f"CSV;python;czysty;{n};{med:.6f};{gflops(n, med):.4f}")

# --- Szczebel 2: NumPy -----------------------------------------------------------
n = args.n_numpy
A_np, B_np = rng.uniform(-1, 1, (n, n)), rng.uniform(-1, 1, (n, n))
med, mn, _ = zmierz(lambda: A_np @ B_np, args.powtorzenia)
etykieta = "numpy" if args.watki == 0 else f"numpy_{args.watki}w"
print(f"NumPy          N={n:5d}  mediana={med:9.4f} s  min={mn:9.4f} s  "
      f"{gflops(n, med):8.4f} GFLOPS")
print(f"CSV;python;{etykieta};{n};{med:.6f};{gflops(n, med):.4f}")

print("\nJaka biblioteka BLAS stoi za NumPy na tej maszynie?  ->  python -c \"import numpy; numpy.show_config()\"")
