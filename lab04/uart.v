// Port szeregowy (UART): 8 bitów danych, bez parzystości, 1 bit stopu, 115 200 bodów.
// DIV = takty zegara na jeden bit (12 MHz / 115 200 = 104,17 → 104; błąd 0,16 %).
// Linia w spoczynku ma stan 1; bajt to: bit startu (0), 8 bitów danych od najmłodszego, bit stopu (1).

module uart_rx #(parameter DIV = 104) (
    input  wire       clk,
    input  wire       rx,          // zsynchronizowane wejście
    output reg  [7:0] dane,
    output reg        gotowe       // impuls 1 takt po odebraniu bajtu
);
    localparam W = $clog2(DIV) + 1;
    reg [W-1:0] licz = 0;
    reg [3:0]   bit_nr = 0;        // 0: czekanie na start, 1: środek startu, 2..9: dane, 10: stop
    reg [7:0]   sr = 0;
    always @(posedge clk) begin
        gotowe <= 1'b0;
        if (bit_nr == 0) begin
            if (rx == 1'b0) begin                 // zbocze startu: próbkuj w połowie bitu
                licz <= DIV / 2; bit_nr <= 1;
            end
        end else if (licz == DIV - 1) begin
            licz <= 0;
            if (bit_nr == 1) bit_nr <= rx ? 4'd0 : 4'd2;      // środek bitu startu (1 = fałszywy start)
            else if (bit_nr <= 9) begin sr <= {rx, sr[7:1]}; bit_nr <= bit_nr + 1; end   // 8 bitów danych
            else begin                                        // bit stopu
                bit_nr <= 0;
                if (rx == 1'b1) begin dane <= sr; gotowe <= 1'b1; end
            end
        end else licz <= licz + 1;
    end
endmodule

module uart_tx #(parameter DIV = 104) (
    input  wire       clk,
    input  wire       wyslij,      // impuls: zacznij nadawać `dane` (tylko gdy !zajety)
    input  wire [7:0] dane,
    output reg        tx = 1'b1,
    output reg        zajety = 1'b0
);
    localparam W = $clog2(DIV) + 1;
    reg [W-1:0] licz = 0;
    reg [3:0]   bit_nr = 0;
    reg [9:0]   sr = 10'h3FF;      // stop, dane[7:0], start
    always @(posedge clk) begin
        if (!zajety) begin
            if (wyslij) begin
                sr <= {1'b1, dane, 1'b0}; zajety <= 1'b1; licz <= 0; bit_nr <= 0; tx <= 1'b0;
            end
        end else if (licz == DIV - 1) begin
            licz <= 0;
            if (bit_nr == 9) begin zajety <= 1'b0; tx <= 1'b1; end
            else begin bit_nr <= bit_nr + 1; sr <= {1'b1, sr[9:1]}; tx <= sr[1]; end
        end else licz <= licz + 1;
    end
endmodule
