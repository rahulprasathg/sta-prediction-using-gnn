"""Create two original, deterministic functional RTL fixtures (no timing labels)."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'validation/independent_v1'
OUT.mkdir(parents=True,exist_ok=False)

divider='''module fresh_divider16(input clk, input rst, input start,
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
'''

# Eight rotations in Q2.14 radians; fixed constants rounded before synthesis.
angles=[12868,7596,4014,2037,1023,512,256,128]
cordic=['module fresh_cordic8(input clk, input rst, input valid_in,',
        'input signed [15:0] x_in, y_in, angle_in,',
        'output signed [15:0] x_out, y_out, angle_out, output valid_out);']
for i in range(9):
    cordic.append(f'reg signed [15:0] x{i}, y{i}, z{i}; reg v{i};')
cordic+=['assign x_out=x8; assign y_out=y8; assign angle_out=z8; assign valid_out=v8;',
         'always @(posedge clk) begin','if (rst) begin']
for i in range(9):
    cordic.append(f'x{i}<=0; y{i}<=0; z{i}<=0; v{i}<=0;')
cordic+=['end else begin','x0<=x_in; y0<=y_in; z0<=angle_in; v0<=valid_in;']
for i,a in enumerate(angles):
    j=i+1
    cordic += [f'v{j}<=v{i};',f'if (z{i}[15]) begin',
        f'x{j}<=x{i}+(y{i} >>> {i}); y{j}<=y{i}-(x{i} >>> {i}); z{j}<=z{i}+16\'sd{a};',
        'end else begin',
        f'x{j}<=x{i}-(y{i} >>> {i}); y{j}<=y{i}+(x{i} >>> {i}); z{j}<=z{i}-16\'sd{a};',
        'end']
cordic+=['end','end','endmodule']
for name,rtl in [('fresh_divider16',divider),('fresh_cordic8','\n'.join(cordic)+'\n')]:
    folder=OUT/name;folder.mkdir()
    (folder/'rtl.v').write_text(rtl)
    (folder/'constraint.sdc').write_text(f'current_design {name}\ncreate_clock -name clk -period 2.0 [get_ports clk]\nset_input_delay -clock clk 0.4 [all_inputs -no_clocks]\nset_output_delay -clock clk 0.4 [all_outputs]\n')
(OUT/'selection.json').write_text(json.dumps(dict(
    designs=['fresh_divider16','fresh_cordic8'],
    provenance='Original deterministic RTL authored for this run, before any synthesis or timing labels. Not copied from or derived from the 13 training netlists.',
    rationale='Two different sequential arithmetic structures: iterative restoring unsigned division and an eight-rotation signed CORDIC pipeline.',
    excluded_candidates=['s820','s1423'],
    exclusion_reason='User reports at least one was previously used or inspected; neither selected.',
    timing_policy='Both fixed at 2 ns with 0.4 ns I/O delays and benchmark_v1 electrical profile. Never relaxed based on results.',
    limitations='Small authored-circuit evaluation, not a representative external benchmark. CORDIC output is unnormalized with finite-width wraparound and only eight iterations.',
    angles_q14=angles),indent=2)+'\n')
print(OUT)
