#!/usr/bin/env python3
"""raport.py: synteza i rozmieszczenie jednym poleceniem, z raportem w jednej linii.

Działa w środowisku OSS CAD Suite (Windows, Linux, macOS; bez `make`). W tym katalogu:

  python3 raport.py blink                 # blink.v -> blink.bin (do wgrania), raport zasobów i Fmax
  python3 raport.py blink --bity 22       # inna szerokość licznika (parametr BITY) -> blink_22.bin (blink.bin bez zmian)
  python3 raport.py mac                   # MAC 8-bitowy z LUT-ów (nakładka pomiarowa top_pomiar.v)
  python3 raport.py mac --dsp             # to samo, mnożenie w bloku DSP
  python3 raport.py mac --potok --dsp     # wersja potokowa (mac_potok.v)
  python3 raport.py mac --w 16            # inna szerokość danych
  python3 raport.py tabela                # cztery warianty naraz: {mac, potok} x {LUT, DSP}, W = 8
  python3 raport.py tabela --w 4 8 12 16  # przemiatanie szerokości (zadanie dodatkowe)
  python3 raport.py tabela --w 24 --a 54  # szersze dane wymagają szerszego akumulatora (2W + 6); dla W > 16 bez --a
                                          # Yosys obetnie iloczyn do 32 bitów i liczby komórek będą zaniżone
  python3 raport.py mac --dsp --freq 100  # wymagany zegar 100 MHz zamiast 12: co zrobi nextpnr, gdy Fmax jest niższy?
  python3 raport.py mac --seed 3          # inne ziarno rozmieszczenia (rozrzut Fmax)

Co znaczą kolumny:
  komorki  komórki logiczne iCE40 użyte po rozmieszczeniu (LUT4 + przerzutnik + przeniesienie w jednej komórce;
           z 5 280 w iCE40UP5K)
  FF       przerzutniki (bity rejestrów), LUT  tablice LUT4, CARRY  elementy łańcucha przeniesień (sumatory)
  DSP      bloki mnożące SB_MAC16 (z 8),  BRAM  bloki pamięci 4 Kbit (z 30)
  Fmax     najwyższy zegar, przy którym najdłuższa ścieżka rejestr->rejestr zdąży (raport czasowy nextpnr)
Pliki pośrednie i pełne logi w katalogu wyniki/. Ważne ostrzeżenia Yosysa (rejestr przypisany w dwóch
blokach always, przypisanie do `wire` w bloku always, sygnał bez źródła) skrypt wypisuje pod raportem.
"""
import argparse
import re
import subprocess
import sys
from pathlib import Path

TU = Path(__file__).resolve().parent
WYN = TU / "wyniki"
PCF = TU / "icebreaker.pcf"


def czytaj(sciezka):
    """Log narzędzia jako tekst; kodowanie jawnie, bo na Windows domyślne jest cp1250."""
    return open(sciezka, encoding="utf-8", errors="replace").read()


def uruchom(polecenie, log):
    with open(log, "w", encoding="utf-8") as f:
        p = subprocess.run(polecenie, cwd=TU, stdout=f, stderr=subprocess.STDOUT)
    if p.returncode != 0:
        nie_zdazy = re.findall(r"ERROR: (Max frequency for clock .*FAIL at .*)", czytaj(log))
        if nie_zdazy:
            sys.exit(f"nextpnr odmówił: {nie_zdazy[-1]}\n"
                     "Najdłuższa ścieżka rejestr -> rejestr nie zdąży w jednym takcie wymaganego zegara. "
                     "Na płytce taki układ liczyłby ŹLE (nie wolniej), dlatego nextpnr kończy się błędem "
                     "(da się to wyłączyć opcją --timing-allow-fail, ale nie należy).")
        print(czytaj(log)[-3000:])
        sys.exit(f"BŁĄD: {' '.join(polecenie[:1])} zakończył się kodem {p.returncode}; pełny log: {log}")


# Ostrzeżenia Yosysa, które w tym laboratorium prawie zawsze oznaczają błąd w lukach. Yosys z opcją -q
# zapisuje je tylko do logu, więc bez tego student widziałby jedynie dziwne liczby (np. 0 przerzutników).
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


def wypisz_ostrzezenia(ostrzezenia, ff):
    for o in ostrzezenia:
        print(f"UWAGA (Yosys): {o}")
    if ff == 0:
        print("UWAGA: po syntezie nie został ani jeden przerzutnik, więc synteza usunęła układ (nic z niego nie "
              "wychodzi albo nic się w nim nie zmienia). Pusta luka? Jeśli wyżej są ostrzeżenia, zacznij od nich.")


def zlicz_yosys(log, top):
    """Liczby komórek z ostatniej tabeli `stat` dla modułu top (po syntezie)."""
    tekst = czytaj(log)
    czesc = tekst.rsplit(f"=== {top} ===", 1)[-1]
    czesc = re.split(r"^===", czesc, maxsplit=1, flags=re.M)[0]      # tylko tabela tego modułu (bez "design hierarchy")
    def ile(wzor):
        return sum(int(m.group(1)) for m in re.finditer(r"^\s+(\d+)\s+" + wzor + r"\s*$", czesc, re.M))
    return {"FF": ile(r"SB_DFF\w*"), "LUT": ile(r"SB_LUT4"), "CARRY": ile(r"SB_CARRY"),
            "DSP": ile(r"SB_MAC16"), "BRAM": ile(r"SB_RAM40_4K")}


def zlicz_nextpnr(log):
    tekst = czytaj(log)
    lc = re.findall(r"ICESTORM_LC:\s+(\d+)/", tekst)
    f = re.findall(r"Max frequency for clock '[^']+': ([\d.]+) MHz", tekst)
    return {"komorki": int(lc[-1]) if lc else None, "Fmax": float(f[-1]) if f else None}


def wzgl(sciezka):
    """Ścieżka względem katalogu skryptu, z ukośnikami '/': bezpieczna w skrypcie Yosysa także na Windows."""
    return Path(sciezka).resolve().relative_to(TU).as_posix()


def synteza(pliki, top, json_out, log, dsp=False, parametry=None):
    chparam = ""
    if parametry:
        chparam = "chparam " + " ".join(f"-set {k} {v}" for k, v in parametry.items()) + f" {top}; "
    skrypt = (f"read_verilog {' '.join(pliki)}; {chparam}"
              f"synth_ice40 {'-dsp ' if dsp else ''}-top {top} -json {wzgl(json_out)}")
    uruchom(["yosys", "-q", "-l", str(log), "-p", skrypt], WYN / "_yosys_stdout.txt")


def pnr(json_in, asc_out, log, freq=12, pcf=None, seed=None):
    polecenie = ["nextpnr-ice40", "--up5k", "--package", "sg48", "--freq", str(freq),
                 "--json", str(json_in), "--asc", str(asc_out), "-l", str(log), "-q"]
    if seed is not None:
        polecenie += ["--seed", str(seed)]
    if pcf:
        polecenie += ["--pcf", str(pcf)]
    else:
        polecenie += ["--pcf-allow-unconstrained"]
    uruchom(polecenie, WYN / "_nextpnr_stdout.txt")


def raport_blink(args):
    WYN.mkdir(exist_ok=True)
    nazwa = f"blink_{args.bity}"
    synteza(["blink.v"], "blink", WYN / f"{nazwa}.json", WYN / f"{nazwa}_yosys.log",
            parametry={"BITY": args.bity})
    pnr(WYN / f"{nazwa}.json", WYN / f"{nazwa}.asc", WYN / f"{nazwa}_nextpnr.log", freq=args.freq, pcf=PCF,
        seed=args.seed)
    # blink.bin to zawsze wersja domyślna (BITY = 24), ta, którą wgrywa się na stanowisku; inne BITY
    # trafiają do osobnego pliku, żeby `--bity 22` nie podmieniło po cichu pliku do wgrania.
    bin_nazwa = "blink.bin" if args.bity == 24 else f"blink_{args.bity}.bin"
    uruchom(["icepack", str(WYN / f"{nazwa}.asc"), str(TU / bin_nazwa)], WYN / "_icepack.txt")
    y = zlicz_yosys(WYN / f"{nazwa}_yosys.log", "blink")
    n = zlicz_nextpnr(WYN / f"{nazwa}_nextpnr.log")
    rozmiar = (TU / bin_nazwa).stat().st_size
    fmax = f"{n['Fmax']} MHz" if n['Fmax'] else "brak (układ bez rejestrów?)"
    print(f"blink BITY={args.bity}: FF {y['FF']}, LUT {y['LUT']}, CARRY {y['CARRY']}, "
          f"komórki {n['komorki']}/5280, Fmax {fmax} (zegar płytki 12 MHz); "
          f"{bin_nazwa}: {rozmiar} B -> wgranie: iceprog {bin_nazwa}")
    wypisz_ostrzezenia(ostrzezenia_yosys(WYN / f"{nazwa}_yosys.log"), y["FF"])


def wariant_mac(potok, dsp, w, a=32, freq=12, seed=None):
    nazwa = f"mac_{'potok' if potok else 'prosty'}_{'dsp' if dsp else 'lut'}_w{w}"
    synteza(["mac.v", "mac_potok.v", "top_pomiar.v"], "top_pomiar", WYN / f"{nazwa}.json",
            WYN / f"{nazwa}_yosys.log", dsp=dsp, parametry={"MODUL": int(potok), "W": w, "A": a})
    pnr(WYN / f"{nazwa}.json", WYN / f"{nazwa}.asc", WYN / f"{nazwa}_nextpnr.log", freq=freq, seed=seed)
    y = zlicz_yosys(WYN / f"{nazwa}_yosys.log", "top_pomiar")
    n = zlicz_nextpnr(WYN / f"{nazwa}_nextpnr.log")
    return {"wariant": f"{'mac_potok' if potok else 'mac'}, W={w}, {'DSP' if dsp else 'LUT-y'}", **y, **n,
            "ostrzezenia": ostrzezenia_yosys(WYN / f"{nazwa}_yosys.log")}


NAGLOWEK = "| wariant | komórki (z 5280) | FF | LUT | CARRY | DSP (z 8) | BRAM | Fmax [MHz] |\n|---|---|---|---|---|---|---|---|"


def wiersz(r):
    fmax = f"{r['Fmax']:.1f}" if r['Fmax'] else "brak"
    return (f"| {r['wariant']} | {r['komorki']} | {r['FF']} | {r['LUT']} | {r['CARRY']} | {r['DSP']} | "
            f"{r['BRAM']} | {fmax} |")


def raport_mac(args):
    WYN.mkdir(exist_ok=True)
    r = wariant_mac(args.potok, args.dsp, args.w, a=args.a, freq=args.freq, seed=args.seed)
    print(NAGLOWEK)
    print(wiersz(r))
    print("(nakładka pomiarowa dokłada ok. 70 komórek: dwa LFSR po 32 bity i rejestry; odejmij ją w głowie "
          "albo porównuj warianty między sobą)")
    wypisz_ostrzezenia(r["ostrzezenia"], r["FF"])


def raport_tabela(args):
    WYN.mkdir(exist_ok=True)
    print(NAGLOWEK)
    uwagi = []                           # pod tabelą, żeby tabelę dało się skopiować w całości
    for w in args.w:
        for potok in (False, True):
            for dsp in (False, True):
                r = wariant_mac(potok, dsp, w, a=args.a, freq=args.freq, seed=args.seed)
                print(wiersz(r), flush=True)
                for o in r["ostrzezenia"] + (["po syntezie 0 przerzutników: układ został usunięty "
                                              "(pusta luka albo konflikt przypisań)"] if r["FF"] == 0 else []):
                    o = f"{'mac_potok.v' if potok else 'mac.v'}: {o}"
                    if o not in uwagi:
                        uwagi.append(o)
    print("\nNakładka pomiarowa (LFSR, rejestry) to ok. 70 komórek w każdym wierszu. Fmax zależy od ziarna "
          "rozmieszczenia (kilka %): to nie błąd, raport.py mac --seed N pokaże rozrzut.")
    for o in uwagi:
        print(f"UWAGA: {o}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="co", required=True)
    b = sub.add_parser("blink"); b.add_argument("--bity", type=int, default=24)
    m = sub.add_parser("mac"); m.add_argument("--potok", action="store_true"); m.add_argument("--dsp", action="store_true")
    m.add_argument("--w", type=int, default=8); m.add_argument("--a", type=int, default=32, help="szerokość akumulatora; reguła 2W + 6 (powyżej 32 od W = 14); dla W > 16 bez niej Yosys obetnie iloczyn")
    t = sub.add_parser("tabela"); t.add_argument("--w", type=int, nargs="+", default=[8]); t.add_argument("--a", type=int, default=32)
    for p in (b, m, t):
        p.add_argument("--freq", type=float, default=12, help="wymagany zegar w MHz dla nextpnr (płytka: 12)")
        p.add_argument("--seed", type=int, default=None, help="ziarno rozmieszczenia nextpnr (rozrzut Fmax)")
    args = ap.parse_args()
    {"blink": raport_blink, "mac": raport_mac, "tabela": raport_tabela}[args.co](args)
