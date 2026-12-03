#!/usr/bin/env python3
"""Test całego układu top_cyfry przez port szeregowy (bit po bicie, 104 takty na bit). Dla chętnych i dla C8.

Uruchomienie (środowisko OSS CAD Suite, ten katalog; Windows: python zamiast python3):
    python3 test_top.py            # uprząż + siec_sek.v (SEK = 1), 5 cyfr, ok. 30 s
    python3 test_top.py rown       # uprząż + siec_cyfry.v (8 MAC-ów, pokaz 4)
    python3 test_top.py --cyfr 20  # więcej cyfr (ok. 5 s na cyfrę)
Seria bez czekania na odpowiedź (C8) przy 115 200 bodach działa tylko dla `rown`: wersja z 1 MAC-iem liczy
0,2 ms, a w tym czasie przychodzą 2 bajty następnej cyfry, które przepadają (opis w top_cyfry.v).
To ten sam protokół, którym rozmawia skrypt host/cyfry_fpga.py, więc test sprawdza też
kolejność i format bajtów odpowiedzi.
"""
import os
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge, RisingEdge, First, Timer

TU = Path(__file__).resolve().parent
DIV = 104
SEK = os.environ.get("SIEC_WERSJA", "sek") == "sek"


def wczytaj_wzorzec():
    cyfry = []
    for linia in (TU / "wzorzec_siec.txt").read_text().splitlines():
        if linia.startswith("#") or not linia.strip():
            continue
        piksele, _h, wyniki, cyfra, etykieta = linia.split("|")
        cyfry.append((list(map(int, piksele.split())), list(map(int, wyniki.split())),
                      int(cyfra), int(etykieta)))
    return cyfry


async def wyslij_bajt(dut, b):
    bity = [0] + [(b >> i) & 1 for i in range(8)] + [1]
    for bit in bity:
        dut.RX.value = bit
        await ClockCycles(dut.CLK, DIV)


async def odbierz_bajt(dut, limit_taktow=200_000):
    # czekaj na bit startu
    for _ in range(limit_taktow // 8):
        if dut.TX.value == 0:
            break
        await ClockCycles(dut.CLK, 8)
    else:
        raise AssertionError("brak bitu startu na TX")
    await ClockCycles(dut.CLK, DIV // 2)          # środek bitu startu
    assert dut.TX.value == 0, "fałszywy start"
    b = 0
    for i in range(8):
        await ClockCycles(dut.CLK, DIV)
        b |= int(dut.TX.value) << i
    await ClockCycles(dut.CLK, DIV)
    assert dut.TX.value == 1, "brak bitu stopu"
    await ClockCycles(dut.CLK, DIV // 2)
    return b


def dekoduj(odp):
    cyfra = odp[0]
    takty = odp[1] | (odp[2] << 8)
    wyniki = []
    for m in range(10):
        v = int.from_bytes(bytes(odp[3 + 4 * m: 7 + 4 * m]), "little", signed=True)
        wyniki.append(v)
    return cyfra, takty, wyniki


@cocotb.test()
async def test_uart(dut):
    cocotb.start_soon(Clock(dut.CLK, 83, unit="ns").start())
    dut.RX.value = 1
    if os.environ.get("BEZ_PRZYCISKU") == "1":    # jak na płytce po wgraniu: nikt nie wciska zerowania
        dut.BTN_N.value = 1
        await ClockCycles(dut.CLK, 10)
    else:
        dut.BTN_N.value = 0      # zerowanie przyciskiem
        await ClockCycles(dut.CLK, 5)
        dut.BTN_N.value = 1
        await ClockCycles(dut.CLK, 5)

    cyfry = wczytaj_wzorzec()
    ile = int(os.environ.get("ILE_CYFR", 5))
    bledy = 0
    for nr, (piksele, wyniki_wz, cyfra_wz, etykieta) in enumerate(cyfry[:ile]):
        for p in piksele:
            await wyslij_bajt(dut, p)
        odp = [await odbierz_bajt(dut) for _ in range(43)]
        cyfra, takty, wyniki = dekoduj(odp)
        if cyfra != cyfra_wz or wyniki != wyniki_wz:
            bledy += 1
            dut._log.error(f"cyfra {nr}: układ {cyfra} {wyniki}, wzorzec {cyfra_wz} {wyniki_wz}")
        if nr == 0:
            dut._log.info(f"pierwsza cyfra: {cyfra} (etykieta {etykieta}), taktów liczenia: {takty}, "
                          f"diody LED4..LED1 = {int(dut.LED4.value)}{int(dut.LED3.value)}"
                          f"{int(dut.LED2.value)}{int(dut.LED1.value)}")
        assert int(dut.LED1.value) | int(dut.LED2.value) << 1 | int(dut.LED3.value) << 2 | int(dut.LED4.value) << 3 == cyfra
    dut._log.info(f"sprawdzono {ile} cyfr przez UART, błędów: {bledy}")
    assert bledy == 0


@cocotb.test(skip=SEK)
async def test_seria_bez_czekania(dut):
    """Trzy cyfry wysłane jedna za drugą, bez czekania na odpowiedź (jak w mini-projekcie C8):
    piksele kolejnej cyfry przychodzą w trakcie wysyłania odpowiedzi na poprzednią."""
    cocotb.start_soon(Clock(dut.CLK, 83, unit="ns").start())
    dut.RX.value = 1
    dut.BTN_N.value = 0
    await ClockCycles(dut.CLK, 5)
    dut.BTN_N.value = 1
    await ClockCycles(dut.CLK, 5)
    cyfry = wczytaj_wzorzec()[5:8]
    odebrane = []

    async def odbiornik():
        for _ in range(43 * len(cyfry)):
            odebrane.append(await odbierz_bajt(dut))

    zadanie = cocotb.start_soon(odbiornik())
    for piksele, _, _, _ in cyfry:
        for p in piksele:
            await wyslij_bajt(dut, p)
    await zadanie
    for k, (_, wyniki_wz, cyfra_wz, _) in enumerate(cyfry):
        cyfra, takty, wyniki = dekoduj(odebrane[43 * k: 43 * (k + 1)])
        assert cyfra == cyfra_wz and wyniki == wyniki_wz, f"cyfra {k} serii: układ {cyfra}, wzorzec {cyfra_wz}"
    dut._log.info(f"seria {len(cyfry)} cyfr bez czekania na odpowiedź: OK")


@cocotb.test(skip=os.environ.get("PELNY") != "1")
async def test_przerwana_transmisja(dut):
    """10 bajtów, potem cisza > 0,35 s: układ ma zapomnieć początek i poprawnie przyjąć pełną cyfrę."""
    cocotb.start_soon(Clock(dut.CLK, 83, unit="ns").start())
    dut.RX.value = 1
    dut.BTN_N.value = 0
    await ClockCycles(dut.CLK, 5)
    dut.BTN_N.value = 1
    for p in range(10):
        await wyslij_bajt(dut, p)
    await ClockCycles(dut.CLK, (1 << 22) + 1000)
    piksele, wyniki_wz, cyfra_wz, _ = wczytaj_wzorzec()[0]
    for p in piksele:
        await wyslij_bajt(dut, p)
    odp = [await odbierz_bajt(dut) for _ in range(43)]
    cyfra, takty, wyniki = dekoduj(odp)
    assert cyfra == cyfra_wz and wyniki == wyniki_wz


if __name__ == "__main__":
    import sys
    from cocotb_tools.runner import get_runner
    argi = sys.argv[1:]
    wersja = "rown" if "rown" in argi else "sek"
    if "--cyfr" in argi:
        os.environ["ILE_CYFR"] = argi[argi.index("--cyfr") + 1]
    os.environ["SIEC_WERSJA"] = wersja
    runner = get_runner("icarus")
    runner.build(
        sources=[TU / "mac8.v", TU / "siec_sek.v", TU / "siec_cyfry.v", TU / "uart.v", TU / "top_cyfry.v"],
        hdl_toplevel="top",
        includes=[TU],
        parameters={"SEK": 1 if wersja == "sek" else 0},
        build_dir=TU / f"sim_build_top_{wersja}",
        always=True,
        timescale=("1ns", "1ps"),
    )
    runner.test(hdl_toplevel="top", test_module="test_top", test_dir=TU)
