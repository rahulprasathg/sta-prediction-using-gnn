module fresh_divider16(input clk, input rst, input start,
    input [15:0] dividend, input [15:0] divisor,
    output reg [15:0] quotient, output reg [15:0] remainder,
    output reg busy, output reg done);
  reg [15:0] q, d;
  reg [16:0] r;
  reg [4:0] count;
  wire [16:0] shifted = {r[15:0],q[15]};
  wire ge = shifted >= {1'b0,d};
  wire [16:0] next_r = ge ? shifted - {1'b0,d} : shifted;
  wire [15:0] next_q = {q[14:0],ge};
  always @(posedge clk) begin
    if (rst) begin
      q<=0; d<=0; r<=0; count<=0;
      quotient<=0; remainder<=0; busy<=0; done<=0;
    end else begin
      done<=0;
      if (start && !busy) begin
        if (divisor==0) begin
          quotient<=16'hffff; remainder<=dividend; done<=1;
        end else begin
          q<=dividend; d<=divisor; r<=0; count<=0; busy<=1;
        end
      end else if (busy) begin
        r<=next_r; q<=next_q;
        if (count==15) begin
          quotient<=next_q; remainder<=next_r[15:0]; busy<=0; done<=1;
        end else count<=count+1'b1;
      end
    end
  end
endmodule
