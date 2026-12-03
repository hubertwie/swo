// top_pomiar.v: nakładka pomiarowa do syntezy (nie do płytki).
// Otacza MAC rejestrami, żeby raport nextpnr mierzył ścieżkę rejestr -> logika -> rejestr (jak
// w prawdziwym układzie), a nie od nóżki do nóżki. Dane w i x pochodzą z dwóch rejestrów
// przesuwnych LFSR (pseudolosowe, zmieniają się co takt), więc synteza nie może ich uprościć
// do stałych, a liczba nóżek nie zależy od szerokości W. Wyjście acc jest "zwijane" XOR-em do
// jednego bitu, żeby nic nie zostało usunięte jako nieużywane.
// Parametry: MODUL (0 = mac, 1 = mac_potok), W = szerokość danych, A = szerokość akumulatora.

module top_pomiar #(parameter MODUL = 0, W = 8, A = 32) (
    input  wire CLK,
    input  wire WE,      // 1 = zeruj
    output reg  WY
);
    reg [31:0] lfsr_w = 32'hACE1_2345, lfsr_x = 32'h1357_9BDF;
    always @(posedge CLK) begin
        lfsr_w <= {lfsr_w[30:0], lfsr_w[31] ^ lfsr_w[21] ^ lfsr_w[1] ^ lfsr_w[0]};
        lfsr_x <= {lfsr_x[30:0], lfsr_x[31] ^ lfsr_x[21] ^ lfsr_x[1] ^ lfsr_x[0]};
    end
    reg zeruj_r = 0;
    always @(posedge CLK) zeruj_r <= WE;

    wire signed [W-1:0] w = lfsr_w[W-1:0];
    wire signed [W-1:0] x = lfsr_x[W-1:0];
    wire signed [A-1:0] acc;

    generate
        if (MODUL == 0) mac       #(.W(W), .A(A)) u (.clk(CLK), .zeruj(zeruj_r), .licz(1'b1), .w(w), .x(x), .acc(acc));
        else            mac_potok #(.W(W), .A(A)) u (.clk(CLK), .zeruj(zeruj_r), .licz(1'b1), .w(w), .x(x), .acc(acc));
    endgenerate

    always @(posedge CLK) WY <= ^acc;
endmodule
