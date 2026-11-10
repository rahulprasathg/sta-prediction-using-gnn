module fresh_cordic8(input clk, input rst, input valid_in,
input signed [15:0] x_in, y_in, angle_in,
output signed [15:0] x_out, y_out, angle_out, output valid_out);
reg signed [15:0] x0, y0, z0; reg v0;
reg signed [15:0] x1, y1, z1; reg v1;
reg signed [15:0] x2, y2, z2; reg v2;
reg signed [15:0] x3, y3, z3; reg v3;
reg signed [15:0] x4, y4, z4; reg v4;
reg signed [15:0] x5, y5, z5; reg v5;
reg signed [15:0] x6, y6, z6; reg v6;
reg signed [15:0] x7, y7, z7; reg v7;
reg signed [15:0] x8, y8, z8; reg v8;
assign x_out=x8; assign y_out=y8; assign angle_out=z8; assign valid_out=v8;
always @(posedge clk) begin
if (rst) begin
x0<=0; y0<=0; z0<=0; v0<=0;
x1<=0; y1<=0; z1<=0; v1<=0;
x2<=0; y2<=0; z2<=0; v2<=0;
x3<=0; y3<=0; z3<=0; v3<=0;
x4<=0; y4<=0; z4<=0; v4<=0;
x5<=0; y5<=0; z5<=0; v5<=0;
x6<=0; y6<=0; z6<=0; v6<=0;
x7<=0; y7<=0; z7<=0; v7<=0;
x8<=0; y8<=0; z8<=0; v8<=0;
end else begin
x0<=x_in; y0<=y_in; z0<=angle_in; v0<=valid_in;
v1<=v0;
if (z0[15]) begin
x1<=x0+(y0 >>> 0); y1<=y0-(x0 >>> 0); z1<=z0+16'sd12868;
end else begin
x1<=x0-(y0 >>> 0); y1<=y0+(x0 >>> 0); z1<=z0-16'sd12868;
end
v2<=v1;
if (z1[15]) begin
x2<=x1+(y1 >>> 1); y2<=y1-(x1 >>> 1); z2<=z1+16'sd7596;
end else begin
x2<=x1-(y1 >>> 1); y2<=y1+(x1 >>> 1); z2<=z1-16'sd7596;
end
v3<=v2;
if (z2[15]) begin
x3<=x2+(y2 >>> 2); y3<=y2-(x2 >>> 2); z3<=z2+16'sd4014;
end else begin
x3<=x2-(y2 >>> 2); y3<=y2+(x2 >>> 2); z3<=z2-16'sd4014;
end
v4<=v3;
if (z3[15]) begin
x4<=x3+(y3 >>> 3); y4<=y3-(x3 >>> 3); z4<=z3+16'sd2037;
end else begin
x4<=x3-(y3 >>> 3); y4<=y3+(x3 >>> 3); z4<=z3-16'sd2037;
end
v5<=v4;
if (z4[15]) begin
x5<=x4+(y4 >>> 4); y5<=y4-(x4 >>> 4); z5<=z4+16'sd1023;
end else begin
x5<=x4-(y4 >>> 4); y5<=y4+(x4 >>> 4); z5<=z4-16'sd1023;
end
v6<=v5;
if (z5[15]) begin
x6<=x5+(y5 >>> 5); y6<=y5-(x5 >>> 5); z6<=z5+16'sd512;
end else begin
x6<=x5-(y5 >>> 5); y6<=y5+(x5 >>> 5); z6<=z5-16'sd512;
end
v7<=v6;
if (z6[15]) begin
x7<=x6+(y6 >>> 6); y7<=y6-(x6 >>> 6); z7<=z6+16'sd256;
end else begin
x7<=x6-(y6 >>> 6); y7<=y6+(x6 >>> 6); z7<=z6-16'sd256;
end
v8<=v7;
if (z7[15]) begin
x8<=x7+(y7 >>> 7); y8<=y7-(x7 >>> 7); z8<=z7+16'sd128;
end else begin
x8<=x7-(y7 >>> 7); y8<=y7+(x7 >>> 7); z8<=z7-16'sd128;
end
end
end
endmodule
