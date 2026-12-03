// mac.v: jednostka mnożąco-sumująca (multiply-accumulate, MAC) z wykładu 4.
// Jeden takt na parę (w, x): acc <= acc + w*x. To jest cała "arytmetyka" sieci neuronowej.
//
// Parametry: W = szerokość w i x w bitach (int8: 8), A = szerokość akumulatora.
// Dlaczego A = 32? Iloczyn dwóch liczb W-bitowych ma 2W bitów; suma 64 iloczynów potrzebuje
// jeszcze 6 bitów (2^6 = 64): dla W = 8 to 22 bity. 32 to zapas (i tyle ma akumulator bloku DSP).

module mac #(parameter W = 8, A = 32) (
    input  wire                 clk,
    input  wire                 zeruj,   // 1: acc <= 0 (ma pierwszeństwo przed licz)
    input  wire                 licz,    // 1: acc <= acc + w*x
    input  wire signed [W-1:0]  w,
    input  wire signed [W-1:0]  x,
    output reg  signed [A-1:0]  acc
);
    // B1. Uzupełnij blok always @(posedge clk): zerowanie ma pierwszeństwo, potem akumulacja.
    //     Dwie linijki z if/else. Mnożenie liczb ze znakiem: wystarczy `w * x`, bo oba są `signed`.
    always @(posedge clk) begin
        if (zeruj) acc <= 0;
        else if (licz) acc <= acc + (w * x);
    end   // <- zamień
endmodule
