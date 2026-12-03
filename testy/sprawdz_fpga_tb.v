// Instalacja, czesc B -- test symulacyjny dla sprawdz_fpga.v (Icarus Verilog).
`default_nettype none
`timescale 1ns/1ps

module tb;
    reg  clk = 1'b0;
    wire led;

    top dut (.clk(clk), .led(led));

    always #5 clk = ~clk;                 // zegar: okres 10 ns

    initial begin
        $dumpfile("sprawdz_fpga.vcd");    // przebiegi do obejrzenia w GTKWave
        $dumpvars(0, tb);
        repeat (1000) @(posedge clk);
        #1;
        if (dut.licznik == 24'd1000)
            $display("SYMULACJA OK: po 1000 taktach licznik = %0d", dut.licznik);
        else
            $display("SYMULACJA BLAD: po 1000 taktach licznik = %0d (oczekiwano 1000)", dut.licznik);
        $finish;
    end
endmodule
