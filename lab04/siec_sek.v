// siec_sek.v: sieć od cyfr (64 → 32 → 10, ReLU) z JEDNĄ jednostką MAC.
// Ta sama arytmetyka i ten sam interfejs co siec_cyfry.v z pokazu 4 (tam: 8 MAC-ów naraz), więc
// obie wersje wstawia się do tej samej uprzęży (top_cyfry.v) i odpowiadają co do bitu tak samo.
//
// Kolejność liczenia: neuron po neuronie, wejście po wejściu (dwie pętle zagnieżdżone):
//   dla warstwy 1 i 2:  dla każdego neuronu n:  acc = 0;  dla każdego wejścia i:  acc += w[n][i] * x[i];
//                                               odczyt: h[n] (warstwa 1) albo wynik[n] (warstwa 2)
// Arytmetyka (ta sama co w przemiatanie.py i w NumPy):
//   acc1[n] = Σ_i w1q[n][i] · x[i] + b1q[n]           x: piksel 0..16
//   h[n]    = min(max(acc1[n], 0) >> K, 255)          aktywacja 0..255 (8 bitów bez znaku)
//   acc2[m] = Σ_n w2q[m][n] · h[n] + b2q[m],   cyfra = argmax_m acc2[m]
//
// Interfejs: zapisz 64 piksele (we_piksel / adr_piksel / piksel), podaj impuls start;
// po `takty` taktach dostaniesz impuls gotowe razem z cyfra, wyniki (10 × 32 bity) i takty.

module siec_sek #(parameter WA = 32) (
    input  wire              clk,
    input  wire              rst,
    input  wire              we_piksel,
    input  wire [5:0]        adr_piksel,
    input  wire [7:0]        piksel,
    input  wire              start,
    output reg               zajety = 1'b0,
    output reg               gotowe = 1'b0,   // impuls jednotaktowy
    output reg  [3:0]        cyfra  = 4'd0,
    output reg  [10*WA-1:0]  wyniki = 0,      // wyniki[m*WA +: WA] = acc2[m]
    output reg  [15:0]       takty  = 16'd0   // od start do gotowe
);
    `include "params_sek.vh"                  // localparam WB (bitów w słowie pamięci wag), K_SEK (przesunięcie)

    // --- pamięci -------------------------------------------------------------------------------
    reg [7:0]    piksele [0:63];
    reg [7:0]    h       [0:31];              // aktywacje warstwy 1
    // Wagi: JEDNA waga na słowo (1 MAC = 1 waga na takt). Adres = numer neuronu · liczba wejść + wejście:
    //   0 … 2047:     warstwa 1, adres = n·64 + i   (n = 0..31, i = 0..63)
    //   2048 … 2367:  warstwa 2, adres = 2048 + n·32 + i   (n = 0..9, i = 0..31)
    // Odczyt synchroniczny (adres w takcie t, dane po zboczu, w takcie t+1) + ram_style: wtedy
    // synteza kładzie tablicę w blokach BRAM, a nie w setkach komórek logicznych.
    // WB jest zawsze parzyste (2, 4, 6, 8), także dla wag 3-, 5- i 7-bitowych: przemiatanie.py wyjaśnia dlaczego.
    (* ram_style = "block" *)
    reg [WB-1:0] wagi    [0:2367];
    reg [WA-1:0] bias    [0:63];              // 0..31: b1, 32..41: b2
    initial begin
        $readmemh("wagi_sek.hex", wagi);
        $readmemh("bias_sek.hex", bias);
    end

    always @(posedge clk)
        if (we_piksel) piksele[adr_piksel] <= piksel;

    // --- automat stanów i liczniki ---------------------------------------------------------------
    localparam S_IDLE = 3'd0, S_ZERUJ = 3'd1, S_MAC = 3'd2, S_KONIEC = 3'd3,
               S_ODCZYT = 3'd4, S_GOTOWE = 3'd5;
    // Wartość początkowa i zakaz przekodowania automatu: przerzutniki iCE40 startują jako 0, a symulator
    // od „nie wiem” (x). Bez tego pokaz 4 z W4 przeszedł 200/200 w symulacji i milczał na płytce.
    (* fsm_encoding = "none" *) reg [2:0] st = S_IDLE;
    reg        warstwa   = 1'b0;    // 0: 64 → 32, 1: 32 → 10
    reg [4:0]  n         = 5'd0;    // numer neuronu w warstwie
    reg [5:0]  i         = 6'd0;    // numer wejścia
    reg [15:0] takty_lic = 16'd0;

    wire [5:0] i_ost = warstwa ? 6'd31 : 6'd63;   // ostatnie wejście w tej warstwie
    wire [4:0] n_ost = warstwa ? 5'd9  : 5'd31;   // ostatni neuron w tej warstwie

    // --- A1: adres wagi i rejestry odczytu (waga, wejście, sterowanie MAC-a) ------------------------
    // Każda pamięć ma WŁASNY rejestr odczytu (w_r, p_r, h_r), a wybór „piksel czy aktywacja” jest dopiero
    // za rejestrami. Wtedy synteza kładzie każdą pamięć w bloku BRAM (BRAM ma rejestr wyjściowy w środku).
    reg signed [WB-1:0] w_r;              // waga z BRAM
    reg        [7:0]    p_r;              // piksel z pamięci piksele
    reg        [7:0]    h_r;              // aktywacja z pamięci h
    reg                 licz_r  = 1'b0;   // licz dla MAC-a
    reg                 zeruj_r = 1'b0;   // zeruj dla MAC-a
    wire       [11:0]   adr_w;            // adres wagi w[n][i] w pamięci `wagi`
    // >>> LUKA A1
    // A1. Uzupełnij (ok. 7 linii):
    //   1) adres wagi w[n][i] w pamięci `wagi` (układ pamięci: komentarz przy deklaracji `wagi` wyżej):
    //        warstwa 1:  n·64 + i          warstwa 2:  2048 + n·32 + i   (w warstwie 2 i < 32: użyj i[4:0])
    //      assign adr_w = …;      (możesz pisać wprost n*64 + i; mnożenie przez stałą 2^k to tylko przesunięcie)
    //   2) jeden blok always @(posedge clk), który w KAŻDYM takcie:
    //        czyta  w_r z pamięci wagi (adres adr_w),  p_r z pamięci piksele (adres i),  h_r z pamięci h (adres i[4:0]);
    //        (odczyt słowa z pamięci: nazwa[adres], tak jak bias[adr_b] niżej)
    //        ustawia licz_r na 1 dokładnie wtedy, gdy automat jest w stanie S_MAC, a zeruj_r, gdy w S_ZERUJ.
    //   Dlaczego licz i zeruj idą przez rejestr: BRAM oddaje słowo takt PO adresie. Waga dla wejścia i
    //   dociera do MAC-a w takcie po tym, w którym automat był w S_MAC z tym i, więc „licz” musi
    //   przyjść razem z nią, o takt później. Tylko `<=`.
    // <<< LUKA A1
    assign adr_w = warstwa ? (12'd2048 + n * 32 + i[4:0]) : (n * 64 + i);

    always @(posedge clk) begin
        w_r     <= wagi[adr_w];
        p_r     <= piksele[i];
        h_r     <= h[i[4:0]];
        licz_r  <= (st == S_MAC);
        zeruj_r <= (st == S_ZERUJ);
    end
    wire       [7:0]    x_r = warstwa ? h_r : p_r;   // wejście MAC-a: piksel w warstwie 1, aktywacja w warstwie 2

    // --- jedna jednostka MAC (mac8.v: waga int8 × wejście 9-bitowe ze znakiem) -----------------------
    wire signed [WA-1:0] acc;
    wire signed [7:0]    w8 = w_r;        // rozszerzenie znaku, gdy wagi mają mniej niż 8 bitów (WB < 8)
    mac8 #(.WA(WA)) mac (.clk(clk), .zeruj(zeruj_r), .licz(licz_r),
                         .w(w8), .x({1'b0, x_r}), .acc(acc));
    // {1'b0, x_r}: x_r to liczba BEZ znaku 0..255; dopisany bit 0 z przodu robi z niej dodatnią liczbę
    // 9-bitową ze znakiem. Bez tego aktywacja 200 (1100 1000) byłaby dla mnożarki liczbą −56.

    // --- odczyt neuronu: bias, ReLU, przesunięcie, nasycenie, argmax -----------------------------------
    wire        [5:0]    adr_b = warstwa ? (6'd32 + {1'b0, n}) : {1'b0, n};
    wire signed [WA-1:0] suma  = acc + $signed(bias[adr_b]);
    wire signed [WA-1:0] przes = suma >>> K_SEK;                       // dzielenie przez 2^K
    wire        [7:0]    h8    = suma[WA-1] ? 8'd0 :                   // ReLU: ujemna → 0
                                 (przes > 255 ? 8'd255 : przes[7:0]);  // nasycenie zamiast zawinięcia
    reg  signed [WA-1:0] maks = 0;

    always @(posedge clk) begin
        gotowe <= 1'b0;
        if (rst) begin
            st <= S_IDLE; zajety <= 1'b0; takty_lic <= 16'd0;
        end else begin
            if (zajety) takty_lic <= takty_lic + 16'd1;
            case (st)
            S_IDLE: if (start) begin
                st <= S_ZERUJ; zajety <= 1'b1; takty_lic <= 16'd0;
                warstwa <= 1'b0; n <= 5'd0; i <= 6'd0;
                maks <= {1'b1, {(WA-1){1'b0}}}; cyfra <= 4'd0;
            end
            S_ZERUJ: begin st <= S_MAC; i <= 6'd0; end           // zeruj_r = 1 w następnym takcie
            S_MAC: begin                                         // i = 0 … i_ost, jedno wejście na takt
                if (i == i_ost) begin st <= S_KONIEC; i <= 6'd0; end
                else i <= i + 6'd1;
            end
            S_KONIEC: st <= S_ODCZYT;                            // ostatnie w·x dolicza się w tym takcie
            S_ODCZYT: begin                                      // acc ma już sumę dla neuronu n
                if (!warstwa) h[n] <= h8;
                else begin
                    wyniki[n*WA +: WA] <= suma;
                    if (suma > maks) begin maks <= suma; cyfra <= n[3:0]; end
                end
                // >>> LUKA A2
                // A2. Uzupełnij (ok. 8 linii): dokąd po odczycie neuronu n?
                //   - n nie jest ostatnim neuronem warstwy (n != n_ost): następny neuron (n + 1), stan S_ZERUJ;
                //   - ostatni neuron warstwy 1: warstwa 2, znowu od neuronu 0, stan S_ZERUJ;
                //   - ostatni neuron warstwy 2: stan S_GOTOWE.
                //   Każdy if / else z więcej niż jedną instrukcją potrzebuje begin … end (wcięcia nic nie znaczą).
                // <<< LUKA A2
                if (n != n_ost) begin
                    n  <= n + 5'd1;
                    st <= S_ZERUJ;
                end else if (!warstwa) begin
                    warstwa <= 1'b1;
                    n       <= 5'd0;
                    st      <= S_ZERUJ;
                end else begin
                    st <= S_GOTOWE;
                end
            end
            S_GOTOWE: begin
                takty <= takty_lic; gotowe <= 1'b1; zajety <= 1'b0; st <= S_IDLE;
            end
            default: st <= S_IDLE;
            endcase
        end
    end
endmodule
