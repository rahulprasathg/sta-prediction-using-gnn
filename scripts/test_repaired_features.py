"""Small circuit regression for resized-register boundaries and buffered clocks."""
from pathlib import Path
import tempfile
from extract_structural_features_v3 import extract_v3
from extract_constraint_features import extract_constraints

def main():
    netlist="""module gcd(clk, rst, d, y);
input clk;
input rst;
input d;
output y;
wire c, rn, n, q, b, z;
CLKBUF_X3 cb (.A(clk), .Z(c));
INV_X1 reset_inv (.A(rst), .ZN(rn));
INV_X1 before (.A(d), .ZN(n));
DFFR_X2 launch (.CK(c), .RN(rn), .D(n), .Q(q));
BUF_X4 data_buf (.A(q), .Z(b));
INV_X2 logic_inv (.A(b), .ZN(z));
DFF_X2 capture (.CK(c), .D(z), .Q(y));
endmodule
"""
    with tempfile.TemporaryDirectory() as temp:
        folder=Path(temp)/'gcd';folder.mkdir();(folder/'netlist.v').write_text(netlist)
        rows={x['node']:x for x in extract_v3(folder/'netlist.v')}
        assert rows['launch']['node_kind']=='register'
        assert rows['launch']['data_predecessor_count']==1
        assert rows['capture']['node_kind']=='register' and rows['capture']['logic_depth']==2
        assert rows['data_buf']['logic_depth']==1
        assert rows['data_buf']['upstream_2hop_DFFR_count']==1
        assert rows['data_buf']['upstream_2hop_INV_count']==0
        assert rows['capture']['upstream_2hop_BUF_count']==1
        assert rows['capture']['data_predecessor_count']==1
        assert rows['launch']['data_input_pin_count']==1
        metadata=extract_constraints(folder)
        assert len(metadata)==3 and all(x['endpoint_clock']=='clk' for x in metadata)
    print('PASS: resized-register boundaries, reset/clock exclusion, buffer counts, buffered-clock mapping')
if __name__=='__main__': main()
