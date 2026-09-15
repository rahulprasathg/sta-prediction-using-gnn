# FYP Progress

## Roadmap
1. Toolchain validation — COMPLETE
2. RTL design selection — IN PROGRESS (next step)
3. Manual end-to-end tracing of one design
4. Graph parser construction and visual validation
5. Pipeline automation
6. XGBoost baseline
7. GNN implementation (PyTorch Geometric)

## Status
- Toolchain validated end-to-end: RTL -> Yosys synthesis -> gate-level netlist -> OpenSTA timing report.
- 4-bit counter mapped to Nangate45 cells, real slack values produced under 2ns clock constraint.
- Prediction target: per-endpoint slack (node regression, PyTorch Geometric).
- RTL source: OpenROAD-flow-scripts designs (flow/designs/) — cherry-pick RTL/SDC files.

## Environment
- WSL2 Ubuntu, user: rahul
- Yosys 0.33
- OpenSTA 3.1.0 at /home/rahul/OpenSTA/build/sta
- Nangate45 lib: /home/rahul/OpenSTA/test/nangate45/Nangate45_typ.lib
- Project dir: ~/fyp

Pushed to github.