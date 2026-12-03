// mac8: jednostka mnożąco-sumująca (multiply-accumulate, MAC), jeden takt na parę (w, x).
// w: waga int8 (ze znakiem), x: aktywacja 0..255 (bez znaku; podana jako 9 bitów ze znakiem,
// żeby mnożenie było "signed × signed" i trafiło do bloku DSP w całości).
// Z opcją -dsp syntezy mnożarka i sumator lądują w bloku SB_MAC16 układu iCE40.
module mac8 #(parameter WA = 32) (
    input  wire                 clk,
    input  wire                 zeruj,   // acc <= 0
    input  wire                 licz,    // acc <= acc + w*x
    input  wire signed [7:0]    w,
    input  wire signed [8:0]    x,
    output reg  signed [WA-1:0] acc
);
    always @(posedge clk)
        if (zeruj)      acc <= 0;
        else if (licz)  acc <= acc + w * x;
endmodule
