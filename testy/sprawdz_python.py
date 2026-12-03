"""Instalacja, czesc A -- test srodowiska Pythona.  Uruchom:  python sprawdz_python.py"""
import platform
import sys
import time

print("=== Test srodowiska Pythona ===")
print("Python      :", sys.version.split()[0], "|", platform.system(), platform.machine())
if sys.version_info < (3, 10):
    print("  UWAGA: potrzebny Python 3.10 lub nowszy")

try:
    import numpy as np
    print("NumPy       :", np.__version__)
    n = 1024
    a, b = np.random.rand(n, n), np.random.rand(n, n)
    a @ b                                               # rozgrzewka
    t0 = time.perf_counter(); a @ b; t = time.perf_counter() - t0
    print(f"Test NumPy  : macierze {n}x{n}: {t:.4f} s, {2 * n**3 / t / 1e9:.1f} GFLOPS")
except ImportError:
    print("NumPy       : BRAK  ->  pip install numpy      (WYMAGANE)")

for modul, pakiet, po_co in (("matplotlib", "matplotlib", "wykresy"),
                             ("numba", "numba", "lab 1 i lab 2"),
                             ("sklearn", "scikit-learn", "dane i wagi sieci od cyfr"),
                             ("notebook", "notebook", "otwieranie notatnikow .ipynb lokalnie")):
    try:
        m = __import__(modul)
        print(f"{pakiet:12s}:", getattr(m, "__version__", "jest"))
    except ImportError:
        print(f"{pakiet:12s}: brak  ->  pip install {pakiet}      [{po_co}]")
print("=== koniec ===")
