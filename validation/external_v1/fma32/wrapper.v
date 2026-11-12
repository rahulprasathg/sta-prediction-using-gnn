module external_fma32(input clk,input rst,input [31:0] a,b,c,input [1:0] op,input [2:0] roundingMode,output reg [31:0] result,output reg [4:0] exceptions);
reg [31:0] ar,br,cr;reg [1:0] opr;reg [2:0] rm;
wire [32:0] ra,rb,rc,rr;wire [31:0] res;wire [4:0] flags;
fNToRecFN #(8,24) ca(ar,ra);fNToRecFN #(8,24) cb(br,rb);fNToRecFN #(8,24) cc(cr,rc);
mulAddRecFN #(8,24) fma(1'b1,opr,ra,rb,rc,rm,rr,flags);
recFNToFN #(8,24) cv(rr,res);
always @(posedge clk) begin
if(rst)begin ar<=0;br<=0;cr<=0;opr<=0;rm<=0;result<=0;exceptions<=0;end
else begin ar<=a;br<=b;cr<=c;opr<=op;rm<=roundingMode;result<=res;exceptions<=flags;end
end
endmodule
