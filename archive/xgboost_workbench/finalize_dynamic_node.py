from pathlib import Path
import shutil

root = Path('/home/rahul/fyp')
shutil.copyfile(Path(__file__).with_name('validate_dynamic_node.py'), root / 'scripts/validate_dynamic_node.py')
progress = root / 'docs/PROGRESS.md'
text = progress.read_text()
text = text.replace('**Last updated:** 2026-10-09', '**Last updated:** 2026-10-10')
text = text.replace('GCD, UART, and SPI now complete', 'GCD, UART, SPI, and dynamic_node now complete')
text = text.replace('All three graphs match', 'All four graphs match')
text = text.replace('Next design: dynamic_node.', 'Next design: AES.')
row = '| dynamic_node | 9902 | 10233 | 22620 | 2257 / 331 | -1.825 to +1.563 |'
text = text.replace('| spi | 93 | 103 | 189 | 25 / 10 | +1.452 to +1.853 |', '| spi | 93 | 103 | 189 | 25 / 10 | +1.452 to +1.853 |\n' + row)
progress.write_text(text)
entry = '''

## Update — 2026-10-10: dynamic_node pipeline and independent validation

- Ran dynamic_node_top_wrap through flattened synthesis and endpoint dataset
  generation at the existing 2 ns clock and 0.4 ns input/output delays.
- No additional parser changes were needed. All 9,902 cells use supported
  output pins; all 2,257 registers are DFF_X1.
- Graph: 10,233 nodes, 22,620 edges. All 2,588 endpoints have labels:
  2,257 registers and 331 output bits.
- Setup/max endpoint slack: -1.825 to +1.563 ns; reported WNS -1.83 ns,
  TNS -622.66 ns. Earlier timing figures predate this flattened run.
- Exact node/edge match against independent Yosys JSON connectivity using
  Liberty pin directions; complete endpoint coverage and one driver per output.
- No isolated nodes, unexplained undriven nets, or combinational cycles after
  cutting register outputs. Checked 14,457 exported STA path edge occurrences,
  finite labels, and required-minus-arrival consistency.
- Saved endpoint_checks.json, endpoint_labels.csv, labeled_graph.json and
  validation_summary.json in designs/dynamic_node; saved the repeatable
  validator as scripts/validate_dynamic_node.py.

Completed dataset validation: GCD, UART, SPI, dynamic_node. Next: AES.
Step 5 remains in progress; JPEG, ethmac and dual-clock FIFO also remain.
Numerical model features, constraint metadata and cross-design dataset splits
are still required before model training. Changes have not been committed/pushed.
'''
with (root / 'docs/DAILY_LOG.md').open('a') as stream:
    stream.write(entry)
print('Saved validator and updated progress and daily log.')
