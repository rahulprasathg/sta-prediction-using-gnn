module tb;
reg clk=0; always #5 clk=~clk;
reg rst=1,valid_in=0; reg signed [15:0] x_in=0,y_in=0,angle_in=0;
wire signed [15:0] x_out,y_out,angle_out; wire valid_out;
fresh_cordic8 dut(.*);
reg [99:0] vectors[0:255]; integer t;
initial begin
$readmemh("/home/rahul/fyp/results/independent_validation_v1/functional/cordic_vectors.hex",vectors);
repeat(2) @(posedge clk); @(negedge clk); rst=0;
for(t=0;t<264;t=t+1) begin
if(t<256) begin
x_in=vectors[t][99:84]; y_in=vectors[t][83:68]; angle_in=vectors[t][67:52]; valid_in=vectors[t][0];
end else begin x_in=0;y_in=0;angle_in=0;valid_in=0;end
@(posedge clk); #1;
if(t>=8) begin
if(x_out!==vectors[t-8][51:36] || y_out!==vectors[t-8][35:20] || angle_out!==vectors[t-8][19:4] || valid_out!==vectors[t-8][0])
$fatal(1,"FAIL cordic cycle %d",t);
end
@(negedge clk);
end
$display("PASS cordic: 256 streaming vectors, wraparound, signed shifts and validity latency"); $finish;
end
endmodule
