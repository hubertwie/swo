// top_cyfry: sieć od cyfr na IceBreakerze, sterowana z komputera przez port szeregowy (uprząż z pokazu 4 W4).
// Lab 4: parametr SEK wybiera, która sieć jest w środku (ten sam interfejs, te same wyniki co do bitu):
//   SEK = 1: siec_sek.v   (1 MAC, Twoja wersja z lab 4, ok. 2 500 taktów na cyfrę)
//   SEK = 0: siec_cyfry.v (8 MAC-ów w blokach DSP, pokaz 4 z W4, 380 taktów na cyfrę)
//
// Protokół (BAUD bodów, domyślnie 115 200, 8N1; drugi port szeregowy FT2232H na płytce):
//   komputer → układ: 64 bajty pikseli (0..16), wiersz po wierszu;
//   układ → komputer: 43 bajty: [cyfra] [takty lo] [takty hi] [10 × wynik int32, little endian]
// `takty` to liczba taktów zegara od ostatniego odebranego bajtu do gotowego wyniku:
// tyle trwa samo liczenie (reszta to port szeregowy, USB i system operacyjny).
//
// Komputer może wysyłać kolejne cyfry jedna za drugą, bez czekania na odpowiedź: piksele następnej
// cyfry są przyjmowane w trakcie wysyłania odpowiedzi (64 bajty przychodzą dłużej, niż trwa wysłanie 43).
// Ograniczenie: bajt, który przyjdzie w trakcie liczenia, przepada, bo sieć czyta wtedy bufor pikseli.
// Dla SEK = 0 (380 taktów) ma to znaczenie dopiero powyżej ok. 300 000 bodów przy 12 MHz; dla SEK = 1
// (ok. 2 500 taktów, 0,2 ms) przy seriach bez czekania już przy 115 200 bodach (mini-projekt C8).
//
// Diody: zielona (LEDG) miga wolno = układ żyje; czerwona (LEDR) świeci 0,17 s po każdym wyniku;
// PMOD2 (odłamywany): LED1..LED4 = cyfra dwójkowo, LED5 zmienia stan po każdym wyniku.
// Przycisk uBUTTON (BTN_N) = zerowanie.

module top #(parameter F_ZEGAR = 12_000_000, BAUD = 115_200, SEK = 1) (
    input  wire CLK,          // 12 MHz na IceBreakerze (parametr F_ZEGAR; Tang Mega: 50 MHz)
    input  wire RX,
    output wire TX,
    input  wire BTN_N,
    output wire LEDR_N,
    output wire LEDG_N,
    output wire LED1, LED2, LED3, LED4, LED5
);
    // --- synchronizacja wejść -------------------------------------------------
    reg [1:0] rx_s = 2'b11, btn_s = 2'b11;
    always @(posedge CLK) begin rx_s <= {rx_s[0], RX}; btn_s <= {btn_s[0], BTN_N}; end
    wire rst = ~btn_s[1];
    localparam DIV = F_ZEGAR / BAUD;                 // taktów na bit: 104 przy 12 MHz, 434 przy 50 MHz

    // --- odbiór 64 pikseli -----------------------------------------------------
    wire [7:0] rx_dane;
    wire       rx_gotowe;
    uart_rx #(.DIV(DIV)) urx (.clk(CLK), .rx(rx_s[1]), .dane(rx_dane), .gotowe(rx_gotowe));

    reg [5:0]  n = 0;                 // ile pikseli już jest
    reg        start = 0;
    reg [21:0] cisza = 0;             // takty od ostatniego bajtu (do 0,35 s)
    wire       zajety, gotowe;
    reg        wysylanie = 0;

    always @(posedge CLK) begin
        start <= 1'b0;
        if (rst) begin n <= 0; cisza <= 0; end
        else if (rx_gotowe) begin
            cisza <= 0;
            if (!zajety) begin
                if (n == 6'd63) start <= 1'b1;
                n <= n + 6'd1;        // po 63 wraca do 0
            end
        end else if (n != 0) begin
            if (&cisza) n <= 0;       // przerwana transmisja: zacznij od nowa
            else cisza <= cisza + 22'd1;
        end
    end

    // --- sieć ---------------------------------------------------------------------
    wire [3:0]   cyfra;
    wire [319:0] wyniki;
    wire [15:0]  takty;
    generate
        if (SEK) begin : sek
            siec_sek siec (
                .clk(CLK), .rst(rst),
                .we_piksel(rx_gotowe && !zajety), .adr_piksel(n), .piksel(rx_dane),
                .start(start), .zajety(zajety), .gotowe(gotowe),
                .cyfra(cyfra), .wyniki(wyniki), .takty(takty));
        end else begin : rown
            siec_cyfry siec (
                .clk(CLK), .rst(rst),
                .we_piksel(rx_gotowe && !zajety), .adr_piksel(n), .piksel(rx_dane),
                .start(start), .zajety(zajety), .gotowe(gotowe),
                .cyfra(cyfra), .wyniki(wyniki), .takty(takty));
        end
    endgenerate

    // --- odpowiedź: 43 bajty -----------------------------------------------------------
    reg [5:0] k = 0;
    reg       wyslij = 0;
    wire      tx_zajety;
    wire [5:0] kb = k - 6'd3;
    wire [7:0] bajt = (k == 6'd0) ? {4'b0, cyfra} :
                      (k == 6'd1) ? takty[7:0] :
                      (k == 6'd2) ? takty[15:8] : wyniki[kb*8 +: 8];
    reg [7:0] bajt_tx = 0;        // bajt zatrzaśnięty razem z impulsem wyslij
    uart_tx #(.DIV(DIV)) utx (.clk(CLK), .wyslij(wyslij), .dane(bajt_tx), .tx(TX), .zajety(tx_zajety));

    always @(posedge CLK) begin
        wyslij <= 1'b0;
        if (rst) begin wysylanie <= 0; k <= 0; end
        else if (gotowe) begin wysylanie <= 1'b1; k <= 6'd0; end
        else if (wysylanie && !tx_zajety && !wyslij) begin
            if (k == 6'd43) wysylanie <= 1'b0;
            else begin wyslij <= 1'b1; bajt_tx <= bajt; k <= k + 6'd1; end
        end
    end

    // --- diody ------------------------------------------------------------------------
    reg [23:0] puls = 0;
    reg [20:0] czerw = 0;             // ~0,17 s przy 12 MHz
    reg        led5 = 0;
    always @(posedge CLK) begin
        puls <= puls + 24'd1;
        if (gotowe) begin czerw <= 21'h1FFFFF; led5 <= ~led5; end
        else if (czerw != 0) czerw <= czerw - 21'd1;
    end
    assign LEDG_N = ~puls[23];
    assign LEDR_N = ~(czerw != 0);
    assign {LED4, LED3, LED2, LED1} = cyfra;
    assign LED5 = led5;
endmodule
