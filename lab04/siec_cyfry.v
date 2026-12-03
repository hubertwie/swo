// siec_cyfry: sieć od cyfr (64 → 32 → 10, ReLU) jako układ.
// N = 8 jednostek MAC liczy naraz 8 neuronów; warstwa 1 w 4 przebiegach po 64 takty,
// warstwa 2 w 2 przebiegach po 32 takty. Wagi int8 leżą w BRAM: jedno słowo = 8 wag
// (po jednej dla każdego z 8 neuronów przebiegu), więc jeden odczyt na takt karmi 8 MAC-ów.
//
// Arytmetyka (ta sama co w wagi/kwantyzacja.py):
//   acc1[n] = sum_i w1q[n][i] * x[i]            x: piksel 0..16
//   h[n]    = sat255( relu(acc1[n] + b1q[n]) >> K )
//   acc2[m] = sum_n w2q[m][n] * h[n] + b2q[m]
//   cyfra   = argmax_m acc2[m]
//
// Interfejs: zapisz 64 piksele (we_piksel/adr_piksel/piksel), podaj impuls start,
// po `takty` taktach dostaniesz impuls gotowe razem z cyfra, wyniki (10 x 32 bity) i takty.

`ifndef WAGI_HEX
`define WAGI_HEX "wagi.hex"
`endif
`ifndef BIAS_HEX
`define BIAS_HEX "bias.hex"
`endif

module siec_cyfry #(parameter N = 8, WA = 32) (
    input  wire              clk,
    input  wire              rst,
    input  wire              we_piksel,
    input  wire [5:0]        adr_piksel,
    input  wire [7:0]        piksel,
    input  wire              start,
    output reg               zajety,
    output reg               gotowe,     // impuls jednotaktowy
    output reg  [3:0]        cyfra,
    output reg  [10*WA-1:0]  wyniki,     // wyniki[m*WA +: WA] = acc2[m]
    output reg  [15:0]       takty       // od start do gotowe
);
    `include "params.vh"                 // localparam K_PRZESUNIECIE

    // --- pamięci -----------------------------------------------------------
    reg [7:0]      piksele [0:63];
    reg [7:0]      h       [0:31];
    (* ram_style = "block" *)
    reg [N*8-1:0]  wagi    [0:511];      // 0..255: warstwa 1, 256..319: warstwa 2
    reg [WA-1:0]   bias    [0:63];       // 0..31: b1, 32..41: b2
    initial begin
        $readmemh(`WAGI_HEX, wagi);
        $readmemh(`BIAS_HEX, bias);
    end

    always @(posedge clk)
        if (we_piksel) piksele[adr_piksel] <= piksel;

    // --- automat ------------------------------------------------------------
    localparam S_IDLE = 3'd0, S_ZERUJ = 3'd1, S_MAC = 3'd2, S_KONIEC = 3'd3,
               S_ODCZYT = 3'd4, S_GOTOWE = 3'd5;
    // Wartość początkowa i zakaz przekodowania automatu są potrzebne na płytce: przerzutniki iCE40 startują
    // jako 0, a Yosys domyślnie przekodowuje automat na 6 bitów „jeden z N” (one-hot), w którym 000000
    // nie jest żadnym stanem; automat stał wtedy do pierwszego wciśnięcia przycisku (poprawka 9.11.2026).
    (* fsm_encoding = "none" *) reg [2:0] st = S_IDLE;
    reg       warstwa;      // 0: 64→32, 1: 32→10
    reg [1:0] przebieg;     // warstwa 0: 0..3, warstwa 1: 0..1
    reg [5:0] i;            // indeks wejścia
    reg [2:0] j;            // indeks neuronu przy odczycie
    reg [15:0] takty_lic;

    wire [5:0] i_ost = warstwa ? 6'd31 : 6'd63;
    wire [8:0] adr_w = warstwa ? (9'd256 + {3'b0, przebieg[0], i[4:0]})
                               : {1'b0, przebieg, i};

    // potok: adres w takcie t, dane w t+1, MAC w t+1 (zbocze kończące t+1)
    reg [N*8-1:0] slowo;
    reg [7:0]     x_r;
    reg           licz_r, zeruj_r;
    always @(posedge clk) begin
        slowo   <= wagi[adr_w];
        x_r     <= warstwa ? h[i[4:0]] : piksele[i];
        licz_r  <= (st == S_MAC);
        zeruj_r <= (st == S_ZERUJ);
    end

    // --- N jednostek MAC ------------------------------------------------------
    wire signed [WA-1:0] acc [0:N-1];
    genvar g;
    generate for (g = 0; g < N; g = g + 1) begin : mac
        mac8 #(.WA(WA)) u (
            .clk(clk), .zeruj(zeruj_r), .licz(licz_r),
            .w(slowo[8*g +: 8]), .x({1'b0, x_r}), .acc(acc[g]));
    end endgenerate

    // --- odczyt: bias, ReLU, przesunięcie, nasycenie, argmax ------------------------
    wire [5:0] nr = {warstwa, przebieg, j} ;             // numer neuronu w warstwie (0..31 / 0..15)
    wire [5:0] adr_b = warstwa ? (6'd32 + {2'b0, przebieg[0], j}) : {1'b0, przebieg, j};
    wire signed [WA-1:0] suma = acc[j] + $signed(bias[adr_b]);
    wire signed [WA-1:0] przes = suma >>> K_PRZESUNIECIE;
    wire [7:0] h8 = suma[WA-1] ? 8'd0 : (przes > 255 ? 8'd255 : przes[7:0]);
    reg signed [WA-1:0] maks;
    wire [3:0] nr2 = {przebieg[0], j};                  // numer neuronu warstwy 2 (0..15)

    always @(posedge clk) begin
        gotowe <= 1'b0;
        if (rst) begin
            st <= S_IDLE; zajety <= 1'b0; takty_lic <= 16'd0;
        end else begin
            if (zajety) takty_lic <= takty_lic + 16'd1;
            case (st)
            S_IDLE: if (start) begin
                st <= S_ZERUJ; zajety <= 1'b1; takty_lic <= 16'd0;
                warstwa <= 1'b0; przebieg <= 2'd0; i <= 6'd0; j <= 3'd0;
                maks <= {1'b1, {(WA-1){1'b0}}}; cyfra <= 4'd0;
            end
            S_ZERUJ: begin st <= S_MAC; i <= 6'd0; end
            S_MAC: begin
                if (i == i_ost) begin st <= S_KONIEC; i <= 6'd0; end
                else i <= i + 6'd1;
            end
            S_KONIEC: begin st <= S_ODCZYT; j <= 3'd0; end      // ostatnie w*x dolicza się w tym takcie
            S_ODCZYT: begin
                if (!warstwa) begin
                    h[{przebieg, j}] <= h8;
                end else if (nr2 < 4'd10) begin
                    wyniki[nr2*WA +: WA] <= suma;
                    if (suma > maks) begin maks <= suma; cyfra <= nr2; end
                end
                if (j == 3'd7) begin
                    if (!warstwa) begin
                        if (przebieg == 2'd3) begin warstwa <= 1'b1; przebieg <= 2'd0; end
                        else przebieg <= przebieg + 2'd1;
                        st <= S_ZERUJ;
                    end else begin
                        if (przebieg == 2'd1) st <= S_GOTOWE;
                        else begin przebieg <= 2'd1; st <= S_ZERUJ; end
                    end
                end
                j <= j + 3'd1;
            end
            S_GOTOWE: begin
                takty <= takty_lic; gotowe <= 1'b1; zajety <= 1'b0; st <= S_IDLE;
            end
            default: st <= S_IDLE;
            endcase
        end
    end
endmodule
