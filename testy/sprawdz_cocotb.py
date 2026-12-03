#!/usr/bin/env python3
"""Test cocotb (część B instrukcji, punkt B5): czy symulacja z testem w Pythonie działa przed lab 3.

Linux / macOS: w oknie z aktywnym OSS CAD Suite:   python3 sprawdz_cocotb.py
Windows:       w oknie z aktywnym OSS CAD Suite:   python sprawdz_cocotb.py
               (python = Twój Python z części A z zainstalowanym cocotb; python3 to Python z pakietu,
                który na Windows cocotb NIE ma)

Skrypt sam tworzy mały układ (4-bitowy licznik), symuluje go w Icarus Verilog i sprawdza w Pythonie,
że po 20 taktach licznik pokazuje 20 mod 16 = 4. Pliki robocze trafiają do katalogu sprawdz_cocotb_build.
"""
import shutil
import sys
from pathlib import Path

TU = Path(__file__).resolve().parent
BUD = TU / "sprawdz_cocotb_build"

try:
    import cocotb
    from cocotb.clock import Clock
    from cocotb.triggers import ClockCycles, FallingEdge
except ImportError:
    print("BRAK cocotb w tym Pythonie:", sys.executable)
    print("  Windows: python -m pip install cocotb==2.1.0  (w Pythonie z części A), potem: python sprawdz_cocotb.py")
    print("  Linux/macOS: uruchom w oknie z aktywnym OSS CAD Suite: python3 sprawdz_cocotb.py")
    sys.exit(1)

LICZNIK_V = """
module licznik (input wire clk, output reg [3:0] q);
    initial q = 4'd0;
    always @(posedge clk) q <= q + 4'd1;
endmodule
"""


@cocotb.test()
async def test_licznik(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await ClockCycles(dut.clk, 20)
    await FallingEdge(dut.clk)
    assert int(dut.q.value) == 20 % 16, f"licznik = {int(dut.q.value)}, oczekiwane {20 % 16}"


if __name__ == "__main__":
    from cocotb_tools.runner import get_runner, get_results
    print(f"Python : {sys.executable} ({sys.version.split()[0]})")
    print(f"cocotb : {cocotb.__version__}")
    for prog in ("iverilog", "vvp"):
        sciezka = shutil.which(prog)
        print(f"{prog:7}: {sciezka or 'BRAK: aktywuj OSS CAD Suite w tym oknie (punkt B3)'}")
        if not sciezka:
            sys.exit(1)
    BUD.mkdir(exist_ok=True)
    (BUD / "licznik.v").write_text(LICZNIK_V)
    runner = get_runner("icarus")
    runner.build(sources=[BUD / "licznik.v"], hdl_toplevel="licznik", build_dir=BUD, always=True,
                 timescale=("1ns", "1ps"))
    wyniki = runner.test(hdl_toplevel="licznik", test_module="sprawdz_cocotb", test_dir=TU, build_dir=BUD,
                         results_xml=str(BUD / "results.xml"))
    testy, bledy = get_results(wyniki)
    print()
    print("COCOTB OK: symulacja z testem w Pythonie działa" if testy == 1 and bledy == 0
          else f"COCOTB: BŁĄD ({bledy} z {testy} testów nie przeszło); wklej cały wydruk prowadzącemu")
