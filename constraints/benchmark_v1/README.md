# Experimental benchmark interface profile v1

Prepared 2026-10-19. This is a controlled core-level experiment, not an external hardware specification. Validated only on the separately repaired GCD candidate so far. Do not replace original SDC files or ML labels with these results.

## Assumptions and rationale

| Setting | Value | Rationale |
|---|---|---|
| Non-clock input driver | BUF_X1, A to Z | A small standard-cell driver provides load-dependent input slew rather than an ideal source. This models an on-chip interface, not a board driver. |
| Driver input rise/fall transition | 0.040 ns | Round experimental value inside BUF_X1's characterized input-transition range 0.00117378 to 0.198535 ns. Actual design input slew is computed from the driver and its load; it is not fixed at 40 ps. |
| Output pin load | 3.898636 fF per output bit | Four times BUF_X1/A scalar capacitance 0.974659 fF, representing four equivalent small-cell inputs. This is not package/board capacitance and excludes external wire load. |
| Ideal-clock transition | 0.040 ns | Explicit nonzero clock slew; ideal clock topology and zero clock insertion remain. |
| Setup uncertainty | 0.050 ns per clock | Fixed illustrative timing budget, not measured jitter or derived from Liberty. |
| Hold uncertainty | 0.020 ns per clock | Separate illustrative budget, not measured skew. |

The uncertainty values are fixed across designs to make the experiment reproducible; they are not optimized against slack or ML accuracy. These values do not guarantee that every arc in every design remains within its characterization table. Sensitivity and per-design electrical checks remain necessary before general adoption.

Source profile.tcl after reading the original SDC and the matching Nangate45_typ.lib. Units are ns and fF, verified directly from the local library; manifest.json records its SHA-256. OpenSTA takes command/report units from the first loaded Liberty: https://openroad.readthedocs.io/en/latest/main/src/sta/doc/Examples.html

Original clock periods, I/O delays, asynchronous groups, and reset exclusions are retained. Non-clock reset ports get a driver model, but existing false paths remain. The profile does not supply missing minimum I/O budgets for FIFO/ETHMAC, model PHY/MDIO protocols, add clock-tree effects, or perform multi-corner signoff. GCD's existing shared min/max I/O delay assumptions are retained, so its hold result remains conditional on them. Do not layer this profile over a future SDC with real interface requirements without reviewing overlap.

## GCD comparison on the same netlist and SPEF

| Metric | Existing constraints | Profile v1 |
|---|---:|---:|
| Worst setup slack (ns) | 0.824621 | 0.745226 |
| Worst reported min-path slack (ns) | 0.109392 | 0.091239 |
| Capacitance/slew violations | 0 | 0 |
| Unique labeled endpoints | 53 | 53 |

Both runs used results/electrical_repair/gcd/post_repair.v and post_repair.spef. No additional repair or netlist modification was performed. Endpoint identities match. check_setup emitted no diagnostics; effective.sdc confirms applied driver/load/clock settings.

Reports and runnable OpenSTA scripts are in results/constraint_profile/gcd/{baseline,benchmark_v1}. Run each run.tcl with /home/rahul/OpenSTA/build/sta -no_init -exit. The comparison.json file records the observed metrics. The original datasets have not been regenerated.

Before adopting across the dataset: audit the profile on all designs, inspect driver loads and characterization ranges, repair/revalidate candidates where necessary, and retain explicit setup-only scope where minimum I/O budgets are absent. Routing and clock-tree signoff are outside this experiment.
