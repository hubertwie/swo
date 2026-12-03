#!/usr/bin/env python3
"""Test A1: blink.v w symulacji. Uruchomienie (środowisko OSS CAD Suite):  python3 test_blink.py
(na Windows: python test_blink.py, z cocotb doinstalowanym do własnego Pythona; punkt B5 instrukcji instalacji)

Symulujemy z BITY = 6 zamiast 24 (2^24 taktów to 17 mln kroków symulacji; 2^6 = 64 wystarczy,
bo układ jest ten sam, tylko krótszy). Sprawdzamy, co ile taktów zmienia stan każda dioda,
z przyciskiem puszczonym i wciśniętym.
"""
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge

BITY = 6


async def okres_zmian(dut, sygnal, takty=512):
    """Co ile taktów sygnał zmienia stan (mierzone przez `takty` taktów); zwraca zbiór odstępów."""
    odstepy, ostatni, licznik = [], int(sygnal.value), 0
    for _ in range(takty):
        await FallingEdge(dut.CLK)      # próbkujemy między zboczami, gdy stan jest ustalony
        licznik += 1
        if int(sygnal.value) != ostatni:
            odstepy.append(licznik)
            ostatni, licznik = int(sygnal.value), 0
    return set(odstepy[1:])             # pierwszy odstęp jest niepełny (nie wiemy, w jakiej fazie zaczęliśmy)


@cocotb.test()
async def test_zielona_puszczony(dut):
    cocotb.start_soon(Clock(dut.CLK, 83, unit="ns").start())
    dut.BTN_N.value = 1
    await ClockCycles(dut.CLK, 2 ** BITY)          # ustal fazę
    o = await okres_zmian(dut, dut.LEDG_N)
    assert o == {2 ** (BITY - 1)}, f"zielona dioda zmienia stan co {o} taktów, oczekiwano {2 ** (BITY - 1)}"


@cocotb.test()
async def test_zielona_wcisniety(dut):
    cocotb.start_soon(Clock(dut.CLK, 83, unit="ns").start())
    dut.BTN_N.value = 0
    await ClockCycles(dut.CLK, 2 ** BITY)
    o = await okres_zmian(dut, dut.LEDG_N)
    assert o == {2 ** (BITY - 4)}, f"z wciśniętym przyciskiem: co {o} taktów, oczekiwano {2 ** (BITY - 4)} (8x szybciej)"


@cocotb.test()
async def test_czerwona(dut):
    cocotb.start_soon(Clock(dut.CLK, 83, unit="ns").start())
    dut.BTN_N.value = 1
    await ClockCycles(dut.CLK, 2 ** BITY)
    o = await okres_zmian(dut, dut.LEDR_N)
    assert o == {2 ** (BITY - 2)}, f"czerwona: co {o} taktów, oczekiwano {2 ** (BITY - 2)} (2x szybciej niż zielona)"


if __name__ == "__main__":
    from cocotb_tools.runner import get_runner
    TU = Path(__file__).resolve().parent
    runner = get_runner("icarus")
    runner.build(sources=[TU / "blink.v"], hdl_toplevel="blink", parameters={"BITY": BITY},
                 build_dir=TU / "sim_build_blink", always=True, timescale=("1ns", "1ps"))
    runner.test(hdl_toplevel="blink", test_module="test_blink", test_dir=TU)
