"""Independent RTL simulation checks; no timing engine or reference labels."""
import json
import random
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
SOURCE=ROOT/'validation/independent_v1'
OUT=ROOT/'results/independent_validation_v1/functional'

def run(name,tb):
    folder=OUT/name;folder.mkdir(parents=True,exist_ok=False)
    (folder/'tb.v').write_text(tb)
    tool=ROOT/'validation_tools/local/usr'
    subprocess.run([str(tool/'bin/iverilog'),'-B',str(tool/'lib/x86_64-linux-gnu/ivl'),'-g2012','-s','tb','-o',str(folder/'test.vvp'),str(SOURCE/name/'rtl.v'),str(folder/'tb.v')],check=True)
    result=subprocess.run([str(tool/'bin/vvp'),str(folder/'test.vvp')],cwd=folder,text=True,capture_output=True,check=True)
    (folder/'simulation.log').write_text(result.stdout+result.stderr)
    assert 'PASS' in result.stdout and 'FAIL' not in result.stdout
    print(result.stdout.strip())

def main():
    rng=random.Random(20261110)
    vectors=[(0,1),(65535,1),(65535,65535),(12345,0),(1,65535),(65535,2)]
    vectors += [(rng.randrange(65536),rng.randrange(65536)) for _ in range(250)]
    cases='\n'.join(f'check(16\'d{a},16\'d{b});' for a,b in vectors)
    run('fresh_divider16','''module tb;
reg clk=0; always #5 clk=~clk;
reg rst=1,start=0; reg [15:0] dividend=0,divisor=1;
wire [15:0] quotient,remainder; wire busy,done;
fresh_divider16 dut(.*);
task check(input [15:0] a,input [15:0] b);
integer n; reg [15:0] eq,er;
begin
eq=(b==0)?16'hffff:a/b; er=(b==0)?a:a%b;
@(negedge clk); dividend=a; divisor=b; start=1;
@(posedge clk); #1;
@(negedge clk); start=0;
n=0;
while (!done && n<20) begin @(posedge clk); #1; n=n+1; end
if (!done || busy || quotient!==eq || remainder!==er) $fatal(1,"FAIL divider %d / %d",a,b);
@(posedge clk); #1; if(done) $fatal(1,"FAIL done pulse");
end endtask
initial begin
repeat(2) @(posedge clk); @(negedge clk); rst=0;
'''+cases+'''
$display("PASS divider: 256 directed/random transactions including zero divisor"); $finish;
end
endmodule
''')
    def signed(v):
        return ((v+32768)%65536)-32768
    cases=[]
    for i in range(256):
        x,y,z=[rng.randrange(-32768,32768) for _ in range(3)]
        a,b,c=x,y,z
        for shift,angle in enumerate([12868,7596,4014,2037,1023,512,256,128]):
            if c<0:a,b,c=signed(a+(b>>shift)),signed(b-(a>>shift)),signed(c+angle)
            else:a,b,c=signed(a-(b>>shift)),signed(b+(a>>shift)),signed(c-angle)
        cases.append((x,y,z,a,b,c,int(i%3!=0)))
    data='\n'.join(''.join(f'{v&65535:04x}' for v in row[:6])+str(row[6]) for row in cases)+'\n'
    # Use an absolute path so the simulator reads only these functional vectors.
    OUT.mkdir(parents=True,exist_ok=True); vectors_path=OUT/'cordic_vectors.hex';vectors_path.write_text(data)
    run('fresh_cordic8','''module tb;
reg clk=0; always #5 clk=~clk;
reg rst=1,valid_in=0; reg signed [15:0] x_in=0,y_in=0,angle_in=0;
wire signed [15:0] x_out,y_out,angle_out; wire valid_out;
fresh_cordic8 dut(.*);
reg [99:0] vectors[0:255]; integer t;
initial begin
$readmemh("'''+str(vectors_path)+'''",vectors);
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
''')
    (OUT/'summary.json').write_text(json.dumps(dict(status='passed',divider_vectors=256,cordic_vectors=256,
         seed=20261110,scope='RTL behavioral simulation; no timing labels; CORDIC compared with independent Python integer model'),indent=2)+'\n')

if __name__=='__main__':main()
