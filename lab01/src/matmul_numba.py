"""
Lab 1, czesc B -- sciezka awaryjna / dla ciekawych: ta sama drabina co w C++,
ale w Pythonie z Numba.  Uzupelnij funkcje oznaczone TODO.

Numba kompiluje oznaczone funkcje do kodu maszynowego (przez LLVM) przy PIERWSZYM
wywolaniu -- dlatego pierwszy pomiar zawiera czas kompilacji (pulapka pomiarowa!).

    pip install numba
    python matmul_numba.py 1024 [T]
"""
import statistics
import sys
import time

import numpy as np
from numba import njit, prange


@njit(cache=False)
def mnoz_naiwny(A, B, C, N):
    for i in range(N):
        for j in range(N):
            s = 0.0
            for k in range(N):
                s += A[i, k] * B[k, j]
            C[i, j] = s


def mnoz_ikj(A, B, C, N):
    # TODO (szczebel 2): wyzeruj C, zamien kolejnosc petli na i-k-j.
    # Po zaimplementowaniu dodaj nad funkcja dekorator @njit(cache=False).
    raise NotImplementedError


def mnoz_kafelki(A, B, C, N, T):
    # TODO (szczebel 3): kafelki T x T; petle zewnetrzne co T, wewnetrzne i-k-j.
    # Wskazowki (wazne dla wektoryzacji w Numbie):
    #   * granice min(ii + T, N) policz RAZ, przed petlami wewnetrznymi,
    #   * w najbardziej wewnetrznej petli pracuj na widokach wierszy:
    #         c = C[i, jj:j_max];  b = B[k, jj:j_max];  c[j] += a * b[j]
    # Po zaimplementowaniu dodaj dekorator @njit(cache=False).
    raise NotImplementedError


def mnoz_rownolegle(A, B, C, N, T):
    # TODO (szczebel 4, dodatkowy): jak wyzej, ale z @njit(parallel=True)
    # i petla po kafelkach wierszy zapisana jako prange(liczba_blokow).
    raise NotImplementedError


def gflops(n, t):
    return 2.0 * n**3 / t / 1e9


def zmierz(nazwa, f, N, C, wzorzec, powtorzenia=3):
    t0 = time.perf_counter()
    try:
        f()                               # pierwsze wywolanie = kompilacja + obliczenia
    except NotImplementedError:
        print(f"{nazwa:12s} -- nie zaimplementowano --")
        return
    t_pierwsze = time.perf_counter() - t0
    czasy = []
    for _ in range(powtorzenia):
        t0 = time.perf_counter()
        f()
        czasy.append(time.perf_counter() - t0)
    med = statistics.median(czasy)
    blad = float(np.max(np.abs(C - wzorzec)))
    print(f"{nazwa:12s} N={N:5d}  pierwsze wywolanie={t_pierwsze:8.4f} s  mediana={med:8.4f} s  "
          f"{gflops(N, med):8.3f} GFLOPS  max|roznica|={blad:.1e} {'OK' if blad < 1e-6 else 'BLAD!'}")
    print(f"CSV;numba;{nazwa};{N};{med:.6f};{gflops(N, med):.4f}")


if __name__ == "__main__":
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 1024
    T = int(sys.argv[2]) if len(sys.argv) > 2 else 64
    rng = np.random.default_rng(1)
    A, B = rng.uniform(-1, 1, (N, N)), rng.uniform(-1, 1, (N, N))
    C = np.zeros((N, N))
    wz = A @ B
    zmierz("naiwny", lambda: mnoz_naiwny(A, B, C, N), N, C, wz)
    zmierz("ikj", lambda: mnoz_ikj(A, B, C, N), N, C, wz)
    zmierz("kafelki", lambda: mnoz_kafelki(A, B, C, N, T), N, C, wz)
    zmierz("rownolegle", lambda: mnoz_rownolegle(A, B, C, N, T), N, C, wz)
