#!/usr/bin/env python3
"""Test B1/B2: MAC w symulacji, porównanie z liczbami z NumPy (wzorzec_mac.txt).

Uruchomienie (środowisko OSS CAD Suite, ten katalog; na Windows zamiast python3 pisz python, punkt B5 instrukcji):
    python3 test_mac.py           # testuje mac.v        (B1)
    python3 test_mac.py potok     # testuje mac_potok.v  (B2; wynik o jeden takt później)

wzorzec_mac.txt: 64 pary (w, x) = wagi neuronu nr 6 pierwszej warstwy sieci od cyfr (int8)
i piksele cyfry testowej nr 0, oraz suma częściowa po każdej parze (policzona w NumPy).
Test podaje pary takt po takcie (zmienia wejścia na opadającym zboczu zegara, układ czyta je na
narastającym) i sprawdza akumulator po KAŻDYM takcie, nie tylko na końcu.
Przebiegi: sim_build_mac/mac.fst albo sim_build_mac_potok/mac_potok.fst (po teście: gtkwave …; na Linuksie także surfer …).
"""
import os
import sys
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, RisingEdge, FallingEdge

TU = Path(__file__).resolve().parent
POTOK = os.environ.get("MAC_POTOK", "0") == "1"
OPOZNIENIE = 1 if POTOK else 0


def wczytaj_wzorzec():
    pary, sumy = [], []
    for linia in (TU / "wzorzec_mac.txt").read_text().splitlines():
        if linia.startswith("#") or not linia.strip():
            continue
        w, x, s = map(int, linia.split())
        pary.append((w, x))
        sumy.append(s)
    return pary, sumy


def acc_int(dut):
    try:
        return dut.acc.value.to_signed()
    except ValueError:
        return f"X ({dut.acc.value}: wartość nieokreślona; akumulator nigdy nie został ustawiony)"


async def podaj_i_sprawdz(dut, pary, sumy, od=0):
    """Podaje pary od indeksu `od` i sprawdza acc po każdym takcie (z opóźnieniem potoku)."""
    oczekiwane = []                      # kolejka wartości, które mają się pojawić
    for k, (w, x) in enumerate(pary[od:], start=od):
        dut.licz.value = 1
        dut.w.value = w
        dut.x.value = x
        oczekiwane.append(sumy[k])
        await RisingEdge(dut.clk)
        await FallingEdge(dut.clk)
        if len(oczekiwane) > OPOZNIENIE:
            spodz = oczekiwane.pop(0)
            assert acc_int(dut) == spodz, (f"po parze {k} ({w}·{x}): acc = {acc_int(dut)}, "
                                           f"wzorzec {spodz}")
    dut.licz.value = 0
    for _ in range(OPOZNIENIE):          # opróżnij potok
        await RisingEdge(dut.clk)
        await FallingEdge(dut.clk)
        spodz = oczekiwane.pop(0)
        assert acc_int(dut) == spodz, f"po opróżnieniu potoku: acc = {acc_int(dut)}, wzorzec {spodz}"


@cocotb.test()
async def test_64_par(dut):
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    pary, sumy = wczytaj_wzorzec()
    dut.licz.value = 0
    dut.w.value = 0
    dut.x.value = 0
    dut.zeruj.value = 1
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    assert acc_int(dut) == 0, "po zeruj akumulator ma być 0"
    dut.zeruj.value = 0
    await podaj_i_sprawdz(dut, pary, sumy)
    dut._log.info(f"OK: 64 pary, acc = {acc_int(dut)} = NumPy ({sumy[-1]}); "
                  f"{'potok, wynik 1 takt później' if POTOK else 'bez potoku'}")


@cocotb.test()
async def test_licz_0_zatrzymuje(dut):
    """Gdy licz = 0, akumulator stoi, choć na wejściach są liczby."""
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    pary, sumy = wczytaj_wzorzec()
    dut.zeruj.value = 1
    dut.licz.value = 0
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.zeruj.value = 0
    await podaj_i_sprawdz(dut, pary[:10], sumy[:10])
    dut.w.value = 100
    dut.x.value = 100
    dut.licz.value = 0
    for _ in range(5):
        await RisingEdge(dut.clk)
        await FallingEdge(dut.clk)
    assert acc_int(dut) == sumy[9], f"licz = 0, a acc się zmienił: {acc_int(dut)} zamiast {sumy[9]}"


@cocotb.test()
async def test_zeruj_ma_pierwszenstwo(dut):
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    pary, sumy = wczytaj_wzorzec()
    dut.zeruj.value = 1
    dut.licz.value = 0
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.zeruj.value = 0
    await podaj_i_sprawdz(dut, pary[:20], sumy[:20])
    dut.zeruj.value = 1
    dut.licz.value = 1
    dut.w.value = 50
    dut.x.value = 50
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    assert acc_int(dut) == 0, f"zeruj=1 i licz=1 naraz: acc = {acc_int(dut)}, ma być 0"
    dut.zeruj.value = 0
    dut.licz.value = 0
    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    assert acc_int(dut) == 0, "po zerowaniu z licz=0 akumulator ma stać na 0"


if __name__ == "__main__":
    from cocotb_tools.runner import get_runner
    potok = len(sys.argv) > 1 and sys.argv[1] == "potok"
    os.environ["MAC_POTOK"] = "1" if potok else "0"
    modul = "mac_potok" if potok else "mac"
    runner = get_runner("icarus")
    runner.build(sources=[TU / f"{modul}.v"], hdl_toplevel=modul, build_dir=TU / f"sim_build_{modul}",
                 always=True, timescale=("1ns", "1ps"), waves=True)
    runner.test(hdl_toplevel=modul, test_module="test_mac", test_dir=TU, waves=True)
