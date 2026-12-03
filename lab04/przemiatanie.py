#!/usr/bin/env python3
"""przemiatanie.py: cena bitu dla całej sieci od cyfr, liczona dokładnie tak, jak liczy układ.

ZWYKŁY Python z numpy (część A instalacji), nie python3 z OSS CAD Suite (ten nie ma numpy).
Na Windows to po prostu `python` w tym samym oknie co reszta.

  python przemiatanie.py                 # tabela: wagi na B = 8, 7, …, 2 bitach (aktywacje zawsze 8 bitów)
  python przemiatanie.py --wykres        # to samo + wykres przemiatanie.png
  python przemiatanie.py --zapisz 4      # pliki dla układu z wagami 4-bitowymi (zadanie dodatkowe)
  python przemiatanie.py --zapisz 8      # powrót do 8 bitów (tak jest w paczce)

Kwantyzacja: ta sama co w pokazie 4 z W4 (kwantyzacja.py), tylko z liczbą bitów jako parametrem.
  wagi:  wq = round(W · S),  S = (2^(B−1) − 1) / max|W|   (osobno dla warstwy 1 i 2; symetrycznie)
  bias:  b1q = round(b1 · S1 · 16),  b2q = round(b2 · S2 · S1 · 16 / 2^K)
  K:     najmniejsze przesunięcie, po którym największa aktywacja warstwy 1 na wszystkich 1797
         cyfrach zbioru mieści się w 8 bitach (kalibracja)
Arytmetyka układu (siec_sek.v i siec_cyfry.v liczą dokładnie to):
  acc1 = Σ w1q·x + b1q          x: piksel 0..16
  h    = min(max(acc1, 0) >> K, 255)
  acc2 = Σ w2q·h + b2q,  cyfra = argmax(acc2)   (przy remisie mniejszy numer, jak w układzie)

--zapisz B nadpisuje: wagi_sek.hex, bias_sek.hex, params_sek.vh, wzorzec_siec.txt, dane/model_sek.npz.
Pliki pokazu 4 (wagi.hex, bias.hex, params.vh, dane/wagi_int8.npz) zostają bez zmian.

Słowo pamięci wag w układzie ma zawsze PARZYSTĄ liczbę bitów (2, 4, 6, 8): waga 3-, 5- albo 7-bitowa leży
w słowie o bit szerszym, z powielonym bitem znaku (ta sama liczba, więc arytmetyka się nie zmienia).
Powód: Yosys 0.70 (OSS CAD Suite 2026-11-08) dla pamięci o słowie 3, 5 albo 7 bitów zostawia w zawartości
bloków BRAM bity nieokreślone (dla 7 bitów: bity 5 i 6 ostatnich 512 słów). Symulacja kodu przechodzi, a układ
po syntezie czyta spod 100–400 adresów inne wagi. Dla słowa 2, 4, 6 i 8 bitów wszystkie 2 368 adresów są
zgodne (sprawdzone 29–30.11.2026 na układzie po syntezie).
"""
import argparse
from pathlib import Path

try:
    import numpy as np
except ImportError:
    raise SystemExit("Brak numpy: ten skrypt uruchamia się ZWYKŁYM Pythonem (część A instalacji), a nie python3 "
                     "z OSS CAD Suite. Linux/macOS: drugie okno terminala bez środowiska OSS (albo /usr/bin/python3); "
                     "Windows: python, nie python3.")

TU = Path(__file__).resolve().parent
DANE = TU / "dane"
SKALA_WE = 16.0          # sieć była uczona na pikselach /16 (0..1); układ dostaje piksele 0..16
N_SLOW = 64 * 32 + 32 * 10


def kwantyzuj(B, W1, b1, W2, b2, X_kal):
    qmax = 2 ** (B - 1) - 1
    S1 = qmax / np.abs(W1).max()
    S2 = qmax / np.abs(W2).max()
    w1q = np.round(W1 * S1).astype(np.int64)
    w2q = np.round(W2 * S2).astype(np.int64)
    b1q = np.round(b1 * S1 * SKALA_WE).astype(np.int64)
    h_kal = np.maximum(0, X_kal @ w1q.T + b1q)
    maxh = int(h_kal.max())
    K = max(0, int(np.ceil(np.log2((maxh + 1) / 256.0))))
    b2q = np.round(b2 * S2 * S1 * SKALA_WE / 2 ** K).astype(np.int64)
    return dict(B=B, w1q=w1q, b1q=b1q, w2q=w2q, b2q=b2q, K=K, maxh=maxh)


def siec_int(m, X):
    acc1 = X @ m["w1q"].T + m["b1q"]
    h = np.minimum(np.maximum(0, acc1) >> m["K"], 255)
    acc2 = h @ m["w2q"].T + m["b2q"]
    return h, acc2, acc2.argmax(1)


def slowo(B):
    """Szerokość słowa pamięci wag w układzie: B zaokrąglone w górę do liczby parzystej (opis na górze pliku)."""
    return B + (B % 2)


def bloki_bram(bity):
    return -(-bity // 4096)      # zaokrąglenie w górę; blok iCE40 ma 4096 bitów


def zapisz(m, X, y):
    B = m["B"]
    WB = slowo(B)                      # słowo pamięci: parzysta liczba bitów
    cyfr_hex = -(-WB // 4)
    maska = (1 << WB) - 1              # uzupełnienie do dwóch na WB bitach (bit znaku powielony)
    slowa = [int(m["w1q"][n, i]) & maska for n in range(32) for i in range(64)]       # adres n·64 + i
    slowa += [int(m["w2q"][n, j]) & maska for n in range(10) for j in range(32)]      # 2048 + n·32 + j
    assert len(slowa) == N_SLOW
    (TU / "wagi_sek.hex").write_text("\n".join(f"{s:0{cyfr_hex}x}" for s in slowa) + "\n")
    bias = np.zeros(64, dtype=np.int64)
    bias[:32], bias[32:42] = m["b1q"], m["b2q"]
    (TU / "bias_sek.hex").write_text("\n".join(f"{int(b) & 0xFFFFFFFF:08x}" for b in bias) + "\n")
    (TU / "params_sek.vh").write_text(
        "// wygenerowane przez przemiatanie.py --zapisz: nie edytuj ręcznie\n"
        f"localparam WB    = {WB};   // bitów w słowie pamięci wag (wagi {B}-bitowe; słowo zawsze parzyste)\n"
        f"localparam K_SEK = {m['K']};   // h = sat255(relu(acc1 + b1) >> K_SEK)\n")
    h, acc2, odp = siec_int(m, X)
    with open(TU / "wzorzec_siec.txt", "w") as f:
        f.write(f"# wagi {B}-bitowe, K = {m['K']}\n")
        f.write("# 64 piksele | 32 aktywacje h warstwy 1 | 10 wyników int32 | cyfra | etykieta\n")
        for xx, hh, aa, c, lab in zip(X, h, acc2, odp, y):
            f.write(" ".join(map(str, xx)) + " | " + " ".join(map(str, hh)) + " | "
                    + " ".join(map(str, aa)) + f" | {c} | {lab}\n")
    np.savez(DANE / "model_sek.npz", w1q=m["w1q"], b1q=m["b1q"], w2q=m["w2q"], b2q=m["b2q"], K=m["K"], B=B)
    print(f"zapisane dla B = {B} (słowo pamięci {WB} bitów, K = {m['K']}): wagi_sek.hex, bias_sek.hex, params_sek.vh, wzorzec_siec.txt, "
          f"dane/model_sek.npz; trafność na 200 cyfrach: {(odp == y).sum()}/200")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--zapisz", type=int, metavar="B", help="zapisz pliki dla układu z wagami B-bitowymi (2..8)")
    ap.add_argument("--wykres", action="store_true", help="zapisz wykres przemiatanie.png (matplotlib)")
    args = ap.parse_args()

    d = np.load(DANE / "wagi_cyfry.npz")
    W1, b1, W2, b2 = (d[k].astype(np.float64) for k in ("W1", "b1", "W2", "b2"))
    t = np.load(DANE / "cyfry_test.npz")
    X, y, wzorzec_float = t["X200"].astype(np.int64), t["y200"].astype(int), t["wzorzec"].astype(int)
    X_kal = np.load(DANE / "cyfry_kalibracja.npz")["X"].astype(np.int64)

    if args.zapisz is not None:
        if not 2 <= args.zapisz <= 8:
            raise SystemExit("B musi być od 2 do 8 (słowo pamięci wag w układzie ma najwyżej 8 bitów)")
        zapisz(kwantyzuj(args.zapisz, W1, b1, W2, b2, X_kal), X, y)
        return

    print(f"float32 (lab 1): trafność {(wzorzec_float == y).sum()}/200\n")
    print("| bity wag B | K | trafność /200 | zgodność z float32 /200 | słowo pamięci [bity] | bity pamięci wag | bloki BRAM na wagi |")
    print("|---|---|---|---|---|---|---|")
    wiersze = []
    for B in range(8, 1, -1):
        m = kwantyzuj(B, W1, b1, W2, b2, X_kal)
        _, _, odp = siec_int(m, X)
        bity = N_SLOW * slowo(B)
        wiersze.append((B, (odp == y).sum(), (odp == wzorzec_float).sum()))
        print(f"| {B} | {m['K']} | {(odp == y).sum()} | {(odp == wzorzec_float).sum()} | {slowo(B)} | {bity} | {bloki_bram(bity)} |")
    print("\nAktywacje (h) mają zawsze 8 bitów. Blok BRAM iCE40 ma 4096 bitów. Słowo pamięci wag "
          "jest zaokrąglone w górę do parzystej liczby bitów (dlaczego: opis na górze tego pliku). Kolumna „bloki BRAM” "
          "to rachunek (2 368 słów × słowo / 4 096, w górę); raport.py pokaże to samo plus 2 bloki na piksele i aktywacje.")

    if args.wykres:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        fig, ax = plt.subplots(figsize=(6.4, 3.6))
        Bs = [w[0] for w in wiersze]
        ax.plot(Bs, [w[1] for w in wiersze], "o-", color="#00693C", label="trafność (etykiety)")
        ax.plot(Bs, [w[2] for w in wiersze], "s--", color="#A71930", label="zgodność z float32")
        ax.axhline((wzorzec_float == y).sum(), color="k", lw=0.6, ls=":", label="trafność float32")
        ax.set_xlabel("bity na wagę (obie warstwy)")
        ax.set_ylabel("cyfr na 200")
        ax.set_ylim(0, 205)
        ax.invert_xaxis()
        ax.legend(loc="lower left", frameon=False)
        ax.grid(alpha=0.3)
        fig.tight_layout()
        fig.savefig(TU / "przemiatanie.png", dpi=150)
        print("wykres: przemiatanie.png")


if __name__ == "__main__":
    main()
