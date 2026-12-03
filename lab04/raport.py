#!/usr/bin/env python3
"""raport.py: synteza i rozmieszczenie całego układu (uprząż + sieć) jednym poleceniem.

Działa w środowisku OSS CAD Suite (Windows, Linux, macOS; bez `make`). W tym katalogu
(na Windows zamiast python3 pisz python):

  python3 raport.py siec                  # Twoja sieć (siec_sek.v, 1 MAC w bloku DSP) w uprzęży -> siec_sek.bin
  python3 raport.py siec --rown           # sieć z pokazu 4 (siec_cyfry.v, 8 MAC-ów) -> siec_rown.bin
  python3 raport.py siec --lut            # mnożarki z LUT-ów zamiast bloków DSP (bitstream: …_lut.bin)
  python3 raport.py tabela                # cztery warianty naraz: {1 MAC, 8 MAC} x {DSP, LUT-y}, ok. 1–2 min
  python3 raport.py siec --seed 3         # inne ziarno rozmieszczenia (rozrzut Fmax, jak na lab 3)
  python3 raport.py siec --freq 30        # wymagany zegar 30 MHz zamiast 12 (zadanie dodatkowe z lab 3)

Kolumny jak na lab 3 (komórki z 5 280, FF, LUT, CARRY, DSP z 8, BRAM z 30, Fmax), a do tego:
  takty    takty liczenia jednej cyfry z symulacji (test_siec.py zapisuje je w wyniki/takty_*.txt)
  liczenie takty / 12 MHz (zegar płytki) i takty / Fmax (gdyby płytka miała zegar równy Fmax)
Tu nie ma nakładki pomiarowej: raport dotyczy całego układu, który trafia na płytkę, razem z portem
szeregowym (ok. 200 komórek), pamięcią pikseli i aktywacji, biasem i argmaxem.
Pliki pośrednie i pełne logi w katalogu wyniki/.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

TU = Path(__file__).resolve().parent
WYN = TU / "wyniki"
PCF = TU / "icebreaker.pcf"
ZRODLA = ["mac8.v", "siec_sek.v", "siec_cyfry.v", "uart.v", "top_cyfry.v"]
F_PLYTKI = 12.0


def czytaj(sciezka):
    """Log narzędzia jako tekst; kodowanie jawnie, bo na Windows domyślne jest cp1250."""
    return open(sciezka, encoding="utf-8", errors="replace").read()


def uruchom(polecenie, log):
    with open(log, "w", encoding="utf-8") as f:
        p = subprocess.run(polecenie, cwd=TU, stdout=f, stderr=subprocess.STDOUT)
    if p.returncode != 0:
        tekst = czytaj(log)
        nie_zdazy = re.findall(r"ERROR: (Max frequency for clock .*FAIL at .*)", tekst)
        if nie_zdazy:
            sys.exit(f"nextpnr odmówił: {nie_zdazy[-1]}\n"
                     "Najdłuższa ścieżka rejestr -> rejestr nie zdąży w jednym takcie wymaganego zegara. "
                     "Na płytce taki układ liczyłby ŹLE (nie wolniej), dlatego nextpnr kończy się błędem.")
        brak_miejsca = re.findall(r"no BELs remaining to implement cell type '(\S+)'", tekst)
        if brak_miejsca:
            sys.exit(f"nextpnr: układ się nie mieści (zabrakło elementów typu {brak_miejsca[-1]} w iCE40UP5K). "
                     "To normalna odpowiedź narzędzia przy za dużym układzie, nie awaria.")
        print(tekst[-3000:])
        sys.exit(f"BŁĄD: {polecenie[0]} zakończył się kodem {p.returncode}; pełny log: {log}")


# Ostrzeżenia Yosysa, które w tym laboratorium prawie zawsze oznaczają błąd w lukach (jak na lab 3).
OSTRZEZENIA = [
    (r"multiple conflicting drivers for (\S+?):",
     "rejestr `{}` jest przypisywany w więcej niż jednym bloku always. Symulacja może przejść, a synteza "
     "wybiera jedno źródło albo usuwa układ. Przypisuj każdy rejestr tylko w jednym bloku."),
    (r"wire '(\S+?)' is assigned in a block",
     "`{}` jest zadeklarowany jako wire, a przypisany w bloku always: zadeklaruj go jako reg."),
    (r"Wire (\S+?)(?: \[\d+\])? is used but has no driver",
     "sygnał `{}` jest używany, ale nic do niego nie przypisuje (pusta luka? literówka w nazwie?)."),
]


def ostrzezenia_yosys(log):
    tekst = czytaj(log)
    wynik = []
    for wzor, opis in OSTRZEZENIA:
        nazwy = []
        for m in re.finditer(wzor, tekst):
            nazwa = m.group(1).split("\\")[-1].split(".")[-1]
            if nazwa not in nazwy:
                nazwy.append(nazwa)
        wynik += [opis.format(n) for n in nazwy]
    return wynik


def zlicz_yosys(log, top="top"):
    """Liczby komórek z ostatniej tabeli `stat` dla modułu top (po syntezie, cała hierarchia spłaszczona)."""
    tekst = czytaj(log)
    czesc = tekst.rsplit(f"=== {top} ===", 1)[-1]
    czesc = re.split(r"^===", czesc, maxsplit=1, flags=re.M)[0]
    def ile(wzor):
        return sum(int(m.group(1)) for m in re.finditer(r"^\s+(\d+)\s+" + wzor + r"\s*$", czesc, re.M))
    return {"FF": ile(r"SB_DFF\w*"), "LUT": ile(r"SB_LUT4"), "CARRY": ile(r"SB_CARRY"),
            "DSP": ile(r"SB_MAC16"), "BRAM": ile(r"SB_RAM40_4K")}


def zlicz_nextpnr(log):
    tekst = czytaj(log)
    lc = re.findall(r"ICESTORM_LC:\s+(\d+)/", tekst)
    f = re.findall(r"Max frequency for clock '[^']+': ([\d.]+) MHz", tekst)
    return {"komorki": int(lc[-1]) if lc else None, "Fmax": float(f[-1]) if f else None}


def takty_z_symulacji(wersja):
    plik = WYN / f"takty_{wersja}.txt"
    if not plik.exists():
        return None
    liczby = plik.read_text().split()
    return int(liczby[0]) if len(liczby) == 1 else None


def wariant(sek, dsp, freq=12, seed=None):
    wersja = "sek" if sek else "rown"
    nazwa = f"siec_{wersja}" + ("" if dsp else "_lut")
    WYN.mkdir(exist_ok=True)
    json_out, asc_out = WYN / f"{nazwa}.json", WYN / f"{nazwa}.asc"
    log_y, log_n = WYN / f"{nazwa}_yosys.log", WYN / f"{nazwa}_nextpnr.log"
    skrypt = (f"read_verilog -I. {' '.join(ZRODLA)}; chparam -set SEK {int(sek)} top; "
              f"synth_ice40 {'-dsp ' if dsp else ''}-top top -json {json_out.relative_to(TU).as_posix()}; stat")
    uruchom(["yosys", "-q", "-l", str(log_y), "-p", skrypt], WYN / "_yosys_stdout.txt")
    polecenie = ["nextpnr-ice40", "--up5k", "--package", "sg48", "--freq", str(freq), "--pcf", str(PCF),
                 "--json", str(json_out), "--asc", str(asc_out), "-l", str(log_n), "-q"]
    if seed is not None:
        polecenie += ["--seed", str(seed)]
    uruchom(polecenie, WYN / "_nextpnr_stdout.txt")
    uruchom(["icepack", str(asc_out), str(TU / f"{nazwa}.bin")], WYN / "_icepack.txt")
    y, n = zlicz_yosys(log_y), zlicz_nextpnr(log_n)
    if y["FF"] < 300:                    # pusta sieć (synteza ją usunęła): taki plik nie powinien trafić na płytkę
        (TU / f"{nazwa}.bin").unlink(missing_ok=True)
    opis = f"{'1 MAC (siec_sek)' if sek else '8 MAC (siec_cyfry)'}, {'DSP' if dsp else 'LUT-y'}"
    return {"wariant": opis, "plik": f"{nazwa}.bin", **y, **n, "takty": takty_z_symulacji(wersja),
            "ostrzezenia": ostrzezenia_yosys(log_y)}


NAGLOWEK = ("| wariant | komórki (z 5280) | FF | LUT | CARRY | DSP (z 8) | BRAM (z 30) | Fmax [MHz] | takty | "
            "liczenie przy 12 MHz | liczenie przy Fmax |\n|---|---|---|---|---|---|---|---|---|---|---|")


def wiersz(r):
    fmax = f"{r['Fmax']:.1f}" if r["Fmax"] else "brak"
    if r["takty"]:
        t12 = f"{r['takty'] / F_PLYTKI:.1f} µs"
        tf = f"{r['takty'] / r['Fmax']:.1f} µs" if r["Fmax"] else "?"
        takty = str(r["takty"])
    else:
        takty, t12, tf = "?", "?", "?"
    return (f"| {r['wariant']} | {r['komorki']} | {r['FF']} | {r['LUT']} | {r['CARRY']} | {r['DSP']} | "
            f"{r['BRAM']} | {fmax} | {takty} | {t12} | {tf} |")


def uwagi(r):
    wynik = list(r["ostrzezenia"])
    if r["FF"] < 300:
        wynik.append("po syntezie zostało bardzo mało przerzutników: synteza usunęła sieć (nic z niej nie wychodzi "
                     "albo nic się w niej nie zmienia). Najpierw niech przejdzie test_siec.py.")
    if r["takty"] is None:
        wersja = "" if "siec_sek" in r["wariant"] else " rown"
        wynik.append(f"takty nieznane: uruchom najpierw python3 test_siec.py{wersja} (zapisze wyniki/takty_*.txt).")
    return wynik


def raport_siec(args):
    r = wariant(not args.rown, not args.lut, freq=args.freq, seed=args.seed)
    print(NAGLOWEK)
    print(wiersz(r))
    plik = TU / r["plik"]
    if plik.exists():
        print(f"\nbitstream: {r['plik']} ({plik.stat().st_size} B)")
    else:
        print(f"\nbitstreamu {r['plik']} nie zapisuję: synteza usunęła sieć (patrz UWAGA niżej).")
    for u in uwagi(r):
        print(f"UWAGA: {u}")


def raport_tabela(args):
    print(NAGLOWEK)
    wszystkie = []
    for sek in (True, False):
        for dsp in (True, False):
            r = wariant(sek, dsp, freq=args.freq, seed=args.seed)
            print(wiersz(r), flush=True)
            wszystkie += [f"{r['wariant']}: {u}" for u in uwagi(r) if u not in wszystkie]
    print("\nFmax zależy od ziarna rozmieszczenia (kilka %): to nie błąd. Na płytkę idzie siec_sek.bin "
          "(1 MAC w DSP); pozostałe pliki .bin są tylko produktem ubocznym.")
    for u in dict.fromkeys(wszystkie):
        print(f"UWAGA: {u}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="co", required=True)
    s = sub.add_parser("siec")
    s.add_argument("--rown", action="store_true", help="siec_cyfry.v z pokazu 4 (8 MAC-ów) zamiast siec_sek.v")
    s.add_argument("--lut", action="store_true", help="bez bloków DSP: mnożarki z LUT-ów")
    t = sub.add_parser("tabela")
    for p in (s, t):
        p.add_argument("--freq", type=float, default=12, help="wymagany zegar w MHz dla nextpnr (płytka: 12)")
        p.add_argument("--seed", type=int, default=None, help="ziarno rozmieszczenia nextpnr (rozrzut Fmax)")
    args = ap.parse_args()
    {"siec": raport_siec, "tabela": raport_tabela}[args.co](args)
