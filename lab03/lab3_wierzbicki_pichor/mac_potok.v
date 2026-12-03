// mac_potok.v: ten sam MAC z rejestrem potokowym (pipeline register) między mnożarką a sumatorem.
// Ścieżka rejestr -> mnożarka -> sumator -> rejestr jest podzielona na dwie krótsze:
// rejestr -> mnożarka -> rejestr `iloczyn` i rejestr -> sumator -> rejestr `acc`.
// Zysk: wyższy Fmax (krótsza najdłuższa ścieżka). Koszt: wynik o jeden takt później
// i jedno dodatkowe pudełko 2W bitów. Przepustowość bez zmian: jedna para na takt.

module mac_potok #(parameter W = 8, A = 32) (
    input  wire                 clk,
    input  wire                 zeruj,
    input  wire                 licz,
    input  wire signed [W-1:0]  w,
    input  wire signed [W-1:0]  x,
    output reg  signed [A-1:0]  acc
);
    reg signed [2*W-1:0] iloczyn = 0;    // etap 1: iloczyn z poprzedniego taktu
    reg                  licz_r  = 0;    // czy iloczyn w rejestrze jest do dodania

    // B2. Uzupełnij: etap 1 zapamiętuje w*x i flagę licz; etap 2 dodaje zapamiętany iloczyn
    //     do acc, jeśli flaga jest ustawiona. Zerowanie zeruje acc ORAZ flagę: para podana razem
    //     z zeruj = 1 ma przepaść, tak jak w mac.v (test to sprawdza).
    //     Podpowiedź: wystarczy jeden blok always; w obu etapach tylko `<=`. Każdy rejestr przypisuj
    //     tylko w JEDNYM bloku always (w dwóch: symulacja może przejść, a synteza usunie układ).
    //     Dwa `<=` do tego samego rejestru w jednym bloku: obowiązuje ostatnie (kolejność ma znaczenie).
    always @(posedge clk) begin
        iloczyn <= w * x;
        licz_r  <= licz;
        if (zeruj) begin
            acc <= 0;
            licz_r <= 0;
        end else if (licz_r) begin
            acc <= acc + iloczyn;
        end
    end
endmodule
