// Instalacja, czesc B -- minimalny uklad do sprawdzenia narzedzi FPGA.
// Licznik 24-bitowy; jego najstarszy bit miga dioda.
`default_nettype none

module top (
    input  wire clk,
    output wire led
);
    reg [23:0] licznik = 24'd0;

    always @(posedge clk)
        licznik <= licznik + 24'd1;

    assign led = licznik[23];
endmodule
