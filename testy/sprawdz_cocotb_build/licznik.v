
module licznik (input wire clk, output reg [3:0] q);
    initial q = 4'd0;
    always @(posedge clk) q <= q + 4'd1;
endmodule
