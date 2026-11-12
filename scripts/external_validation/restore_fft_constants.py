from pathlib import Path
import re, json, hashlib, sys
design = sys.argv[1] if len(sys.argv) > 1 else 'fft64'
assert design in ('fft64', 'rv32im')
P=Path('/home/rahul/fyp/results/external_validation_v1') / design
gold=(P/'flow_input.v').read_text()
text=(P/'post_repair.v').read_text()
target=P/'post_repair_constants_all_v2.v'
audit=P/'constant_restoration_all_v2_audit.json'
assert not target.exists() and not audit.exists()
cell=re.compile(r'(?m)^\s*(\w+)\s+(\S+)\s*\(([^;]*)\);')
pin=re.compile(r'\.(\w+)\(\s*(one_|zero_)\s*\)')
original={m[2]:m[3] for m in cell.finditer(gold)}
changes=[]
unknown=[]
def fix(m):
    def connection(q):
        name,net=q.groups()
        val="1'h1" if net=='one_' else "1'h0"
        body=original.get(m[2])
        expected=re.search(r'\.'+re.escape(name)+r'\(\s*([^)]*?)\s*\)',body or '')
        if expected is None or expected[1].strip()!=val:
            unknown.append((m[2],name,net,expected[1] if expected else None))
            return q[0]
        changes.append(dict(cell=m[2],pin=name,old=net,new=val))
        return '.'+name+'('+val+')'
    body=pin.sub(connection,m[3])
    return m[0][:m.start(3)-m.start()]+body+m[0][m.end(3)-m.start():]
fixed=cell.sub(fix,text)
print('Verified connections:',len(changes),'Unresolved:',len(unknown),flush=True)
print('Unresolved examples:',unknown[:20],flush=True)
assert not unknown, 'Do not guess constant values'
output_changes=[]
if design == 'rv32im':
    checks = [
        "assign mem_d_req_tag_o = 11'h000;",
        "assign mem_i_invalidate_o = 1'h0;",
        r"assign mem_d_addr_o = { \u_lsu.mem_addr_q [31:2], 2'h0 };",
        r"assign mem_i_pc_o = { \u_fetch.pc_f_q [31:2], 2'h0 };",
    ]
    assert all(s in gold for s in checks), 'Original output constants differ'
    assert not re.search(r'assign\s+mem_d_req_tag_o\s*=', fixed)
    assert not re.search(r'assign\s+mem_i_invalidate_o\s*=', fixed)
    for port in ('mem_d_addr_o','mem_i_pc_o'):
        assert not re.search(r'assign\s+'+port+r'\s*\[\s*[01]\s*\]\s*=', fixed)
    assert len(re.findall(r'\bendmodule\b',fixed))==1
    restored = "\n  assign mem_d_req_tag_o = 11'h000;\n  assign mem_i_invalidate_o = 1'b0;\n  assign mem_d_addr_o[1:0] = 2'b00;\n  assign mem_i_pc_o[1:0] = 2'b00;\n"
    fixed=re.sub(r'\bendmodule\b',restored+'\nendmodule',fixed)
    output_changes=['Restore 16 constant output bits verified against flow_input.v']
remaining=[(i+1,s) for i,s in enumerate(fixed.splitlines()) if re.search(r'\b(one_|zero_)\b',s)]
print('Remaining references:',remaining[:10],flush=True)
assert not remaining
assert changes
target.write_text(fixed)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
audit.write_text(json.dumps(dict(reference_sha256=sha(P/'flow_input.v'),
    original_export_sha256=sha(P/'post_repair.v'),candidate_sha256=sha(target),
    verified_connections=len(changes),changes=changes,output_changes=output_changes,
    equivalence='NOT YET CHECKED'),indent=2)+'\n')
print('Complete constant repair saved:',target,flush=True)
