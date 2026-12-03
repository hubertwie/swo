#!/usr/bin/env python3
"""Test części A: sieć od cyfr w symulacji, porównanie co do bitu z NumPy (wzorzec_siec.txt).

Uruchomienie (środowisko OSS CAD Suite, ten katalog; na Windows zamiast python3 pisz python):
    python3 test_siec.py               # siec_sek.v: Twoja wersja z 1 MAC-iem (luki A1 i A2), 20 cyfr
    python3 test_siec.py --cyfr 200    # wszystkie 200 cyfr testowych (ok. 10 s)
    python3 test_siec.py rown          # siec_cyfry.v: 8 MAC-ów z pokazu 4 W4, dla porównania taktów

Trzy testy:
  1. warstwa 1: 32 aktywacje h dla cyfry nr 0 (czy pierwsza warstwa liczy dobrze, zanim spojrzysz na całość);
  2. cała sieć: 10 wyników int32, cyfra i liczba taktów dla 20 (albo --cyfr N) cyfr testowych z lab 1;
  3. start bez zerowania: jak na płytce, gdzie po wgraniu nikt nie wciska przycisku.
wzorzec_siec.txt policzył przemiatanie.py (NumPy) tą samą arytmetyką całkowitą co układ.
Liczba taktów trafia do wyniki/takty_<wersja>.txt (czyta ją raport.py tabela).
Przebiegi: sim_build_<wersja>/<moduł>.fst (gtkwave …).
"""
import os
import sys
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, RisingEdge

TU = Path(__file__).resolve().parent
WERSJA = os.environ.get("SIEC_WERSJA", "sek")
MODUL = "siec_sek" if WERSJA == "sek" else "siec_cyfry"
LIMIT_TAKTOW = 4000           # cała sieć z 1 MAC-iem to ok. 2 500 taktów


def wczytaj_wzorzec():
    cyfry = []
    for linia in (TU / "wzorzec_siec.txt").read_text().splitlines():
        if linia.startswith("#") or not linia.strip():
            continue
        piksele, h, wyniki, cyfra, etykieta = linia.split("|")
        cyfry.append(dict(piksele=list(map(int, piksele.split())), h=list(map(int, h.split())),
                          wyniki=list(map(int, wyniki.split())), cyfra=int(cyfra), etykieta=int(etykieta)))
    return cyfry


def wartosc(sygnal, ze_znakiem=False):
    """Liczba albo None, jeśli w sygnale są bity x/z (nic go jeszcze nie ustawiło)."""
    v = sygnal.value
    if not v.is_resolvable:
        return None
    return v.to_signed() if ze_znakiem else int(v)


async def zegar_i_zerowanie(dut, zeruj=True):
    cocotb.start_soon(Clock(dut.clk, 83, unit="ns").start())     # ok. 12 MHz, jak na płytce
    dut.we_piksel.value = 0
    dut.start.value = 0
    dut.adr_piksel.value = 0
    dut.piksel.value = 0
    dut.rst.value = 1 if zeruj else 0
    await ClockCycles(dut.clk, 3)
    dut.rst.value = 0


async def rozpoznaj(dut, piksele):
    """Wpisuje 64 piksele, daje start, czeka na gotowe. Zwraca (cyfra, wyniki, takty) albo None po limicie."""
    for a, p in enumerate(piksele):
        dut.we_piksel.value = 1
        dut.adr_piksel.value = a
        dut.piksel.value = p
        await RisingEdge(dut.clk)
    dut.we_piksel.value = 0
    dut.start.value = 1
    await RisingEdge(dut.clk)
    dut.start.value = 0
    for _ in range(LIMIT_TAKTOW):
        await RisingEdge(dut.clk)
        if dut.gotowe.value == 1:
            break
    else:
        return None
    w = wartosc(dut.wyniki)
    wyniki = None if w is None else [((w >> (32 * m)) & 0xFFFFFFFF) - ((w >> (32 * m + 31)) & 1) * (1 << 32)
                                     for m in range(10)]
    return wartosc(dut.cyfra), wyniki, wartosc(dut.takty)


def stan_automatu(dut):
    if WERSJA != "sek":
        return ""
    nazwy = {0: "S_IDLE", 1: "S_ZERUJ", 2: "S_MAC", 3: "S_KONIEC", 4: "S_ODCZYT", 5: "S_GOTOWE"}
    st, n, wa = wartosc(dut.st), wartosc(dut.n), wartosc(dut.warstwa)
    return f"stan {nazwy.get(st, st)}, warstwa {wa}, n = {n}"


@cocotb.test()
async def test_1_warstwa1(dut):
    """Aktywacje h warstwy 1 dla cyfry testowej nr 0."""
    await zegar_i_zerowanie(dut)
    c = wczytaj_wzorzec()[0]
    wynik = await rozpoznaj(dut, c["piksele"])
    h = [wartosc(dut.h[k]) for k in range(32)]
    nieustawione = [k for k in range(32) if h[k] is None]
    zle = [k for k in range(32) if h[k] is not None and h[k] != c["h"][k]]
    opis = []
    if wynik is None:
        opis.append(f"brak sygnału gotowe po {LIMIT_TAKTOW} taktach ({stan_automatu(dut)}): automat nie doszedł "
                    "do końca. Luka A2: czy po odczycie neuronu przechodzisz do następnego neuronu (S_ZERUJ), "
                    "po ostatnim neuronie warstwy 1 do warstwy 2, a po ostatnim warstwy 2 do S_GOTOWE?")
    if nieustawione:
        opis.append(f"{len(nieustawione)} z 32 aktywacji to x (nigdy nie zapisane), np. h[{nieustawione[0]}]. "
                    "Pusta luka A1 (akumulator bez wartości: brak zeruj_r/licz_r?) albo automat nie dochodzi "
                    "do tych neuronów (luka A2).")
    if zle:
        pierwsze = ", ".join(f"h[{k}] = {h[k]} (NumPy {c['h'][k]})" for k in zle[:4])
        opis.append(f"{len(zle)} z 32 aktywacji różni się od NumPy: {pierwsze}. "
                    "Jeśli różnice są niewielkie: MAC mnoży wagę i wejście z różnych adresów albo gubi pierwszą "
                    "lub ostatnią parę. BRAM oddaje wagę takt PO adresie, więc wejście x i sygnały licz/zeruj "
                    "też muszą przejść przez rejestr (luka A1). Jeśli duże: sprawdź adres n·64 + i i to, czy akumulator "
                    "jest zerowany przed każdym neuronem (zeruj_r w stanie S_ZERUJ).")
    assert not opis, "\n".join(opis)
    dut._log.info(f"OK: warstwa 1, 32 aktywacje h zgodne z NumPy co do bitu: {h[:8]} …")


@cocotb.test()
async def test_2_cyfry(dut):
    """Cała sieć: wyniki, cyfra i takty dla kolejnych cyfr testowych."""
    await zegar_i_zerowanie(dut)
    cyfry = wczytaj_wzorzec()
    ile = int(os.environ.get("ILE_CYFR", 20))
    bledy, trafne, takty_zb = 0, 0, set()
    for nr, c in enumerate(cyfry[:ile]):
        wynik = await rozpoznaj(dut, c["piksele"])
        assert wynik is not None, (f"cyfra {nr}: brak sygnału gotowe po {LIMIT_TAKTOW} taktach "
                                   f"({stan_automatu(dut)}); najpierw niech przejdzie test 1")
        cyfra, wyniki, takty = wynik
        takty_zb.add(takty)
        trafne += cyfra == c["etykieta"]
        if wyniki != c["wyniki"] or cyfra != c["cyfra"]:
            bledy += 1
            if bledy <= 3:
                dut._log.error(f"cyfra {nr}: układ {cyfra} {wyniki}\n            NumPy {c['cyfra']} {c['wyniki']}")
    (TU / "wyniki").mkdir(exist_ok=True)
    (TU / "wyniki" / f"takty_{WERSJA}.txt").write_text(" ".join(map(str, sorted(takty_zb))) + "\n")
    assert bledy == 0, (f"{bledy} z {ile} cyfr różni się od NumPy. Jeśli test 1 przechodzi, a ten nie: "
                        "warstwa 2 (adres 2048 + n·32 + i, wejście x z pamięci h, odczyt i argmax).")
    assert len(takty_zb) == 1, f"liczba taktów zmienia się między cyframi: {sorted(takty_zb)}"
    if WERSJA == "sek" and takty_zb != {2494}:
        dut._log.warning(f"taktów na cyfrę: {sorted(takty_zb)}, a automat z szablonu daje 2494. Wyniki są dobre, "
                         "więc automat robi coś więcej albo mniej, niż trzeba (np. dodatkowy neuron w warstwie 2); "
                         "sprawdź lukę A2. W zadaniu dodatkowym „mniej taktów” to zamierzone.")
    dut._log.info(f"OK: {ile} cyfr co do bitu jak NumPy, trafnych {trafne}/{ile}; "
                  f"taktów na cyfrę: {takty_zb.pop()} ({MODUL})")


@cocotb.test()
async def test_3_bez_zerowania(dut):
    """Bez impulsu rst: rejestry mają tylko wartości początkowe (jak krzem po wgraniu bitstreamu)."""
    await zegar_i_zerowanie(dut, zeruj=False)
    c = wczytaj_wzorzec()[1]
    wynik = await rozpoznaj(dut, c["piksele"])
    assert wynik is not None, (f"bez zerowania układ nie odpowiada ({stan_automatu(dut)}). Jeśli testy 1 i 2 "
                               "przechodzą, a ten nie: któryś rejestr stanu albo licznik nie ma wartości początkowej "
                               "(= … w deklaracji). Jeśli nie przechodzą: zacznij od nich.")
    cyfra, wyniki, _ = wynik
    assert wyniki == c["wyniki"] and cyfra == c["cyfra"], f"bez zerowania: układ {cyfra} {wyniki}"
    dut._log.info("OK: start bez zerowania (jak na płytce)")


if __name__ == "__main__":
    from cocotb_tools.runner import get_runner
    argi = sys.argv[1:]
    wersja = "rown" if "rown" in argi else "sek"
    if "--cyfr" in argi:
        os.environ["ILE_CYFR"] = argi[argi.index("--cyfr") + 1]
    os.environ["SIEC_WERSJA"] = wersja
    modul = "siec_sek" if wersja == "sek" else "siec_cyfry"
    zrodla = [TU / "mac8.v", TU / f"{modul}.v"]
    runner = get_runner("icarus")
    runner.build(sources=zrodla, hdl_toplevel=modul, includes=[TU], build_dir=TU / f"sim_build_{wersja}",
                 always=True, timescale=("1ns", "1ps"), waves=True)
    runner.test(hdl_toplevel=modul, test_module="test_siec", test_dir=TU, waves=True)
