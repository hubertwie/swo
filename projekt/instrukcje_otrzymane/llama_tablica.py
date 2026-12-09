"""Wiersze do zakładki „Dane” z wyniku llama-bench (-o csv).

    python llama_tablica.py laptop1_cpu.csv [--moc 62,5 --moc-skad Z] [--sprzet "Lenovo T14, Ryzen 7 7840U"]

Dla każdego testu (pp512, tg128, ...) wypisuje pola w kolejności kolumn arkusza, z przecinkiem dziesiętnym.
Przepustowość = tokeny na sekundę (avg_ts). Opóźnienie: przy generowaniu (tg) czas jednego tokenu = 1 / avg_ts,
przy czytaniu polecenia (pp) czas całego polecenia = n_prompt / avg_ts (wsad = n_prompt).
Rozrzut z llama-bench to odchylenie standardowe (stddev_ts), nie maks/mediana jak w naszych notatnikach:
napisz to w karcie wyniku.
"""
import argparse
import csv
import os


def liczba(x, cyfr=1):
    return f"{x:.{cyfr}f}".replace(".", ",")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pliki", nargs="+")
    ap.add_argument("--moc", default="", help="moc w W (z przecinkiem albo kropką)")
    ap.add_argument("--moc-skad", default="", help="Z (zmierzona) albo O (oszacowana)")
    ap.add_argument("--sprzet", default="", help="opis maszyny; domyślnie cpu_info / gpu_info z llama-bench")
    ap.add_argument("--powtorzen", type=int, default=5,
                    help="wartość -r użyta w llama-bench (plik CSV jej nie zawiera); domyślnie 5, jak w instrukcji")
    a = ap.parse_args()

    for plik in a.pliki:
        with open(plik, encoding="utf-8-sig") as f:
            wiersze = [w for w in csv.DictReader(f) if w.get("avg_ts")]
        if not wiersze:
            print(f"{plik}: brak wyników (czy to wynik llama-bench -o csv?)")
            continue
        for w in wiersze:
            ts, sd = float(w["avg_ts"]), float(w.get("stddev_ts") or 0)
            n_p, n_g = int(w.get("n_prompt") or 0), int(w.get("n_gen") or 0)
            test = f"pp{n_p}" if n_g == 0 else (f"tg{n_g}" if n_p == 0 else f"pp{n_p}+tg{n_g}")
            ngl = int(w.get("n_gpu_layers") or 0)
            backend = w.get("backends") or w.get("backend") or ""
            na_karcie = ngl > 0 and backend.upper() not in ("CPU", "")
            sprzet = a.sprzet or (w.get("gpu_info") if na_karcie else w.get("cpu_info")) or ""
            model = os.path.basename(w.get("model_filename", "")) or w.get("model_type", "")
            jak = (f"A4 llama-bench {test}, {model}, {backend}, ngl={ngl}, t={w.get('n_threads')}, "
                   f"build {w.get('build_number')} ({w.get('build_commit')}), tokenów/s, średnia z "
                   f"{a.powtorzen} powtórzeń ± {liczba(sd)} (odchylenie standardowe)")
            print(f"--- {plik}: {test}, {model}, {backend}: {ts:.2f} ± {sd:.2f} tokenów/s")
            for nazwa, wart in [("Zajęcia", "Projekt"), ("Platforma", "GPU" if na_karcie else "CPU"),
                                ("Sprzęt", sprzet), ("wsad", "1" if test.startswith("tg") else str(n_p)),
                                # tg: czas jednego tokenu; pp: czas przeczytania całego polecenia (n_prompt tokenów)
                                ("opóźnienie [µs]", liczba(1e6 / ts if test.startswith("tg") else 1e6 * n_p / ts)),
                                ("przepustowość [1/s]", liczba(ts)),
                                ("moc [W]", a.moc.replace(".", ",")), ("moc: skąd", a.moc_skad),
                                ("jak zmierzono", jak)]:
                print(f"  {nazwa:22s} {wart}")


if __name__ == "__main__":
    main()
