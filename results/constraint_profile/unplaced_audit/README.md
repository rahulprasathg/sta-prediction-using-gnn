# Benchmark v1 audit of the remaining 12 designs

Original unplaced netlists; pin-load-only timing, no wire parasitics. Both cases use identical netlists and original SDCs; only benchmark_v1 adds the profile. These results are not directly comparable to the placed repaired GCD results. No ML labels were replaced.

| Design | Baseline cap/slew | Profile cap/slew | Profile worst reported max slack (ns) |
|---|---:|---:|---:|
| uart | 5/2 | 5/2 | 0.837078 |
| spi | 0/0 | 0/0 | 1.391139 |
| dynamic_node | 78/531 | 78/531 | -1.875408 |
| aes | 209/149 | 210/150 | -2.845368 |
| jpeg | 39/7734 | 41/12898 | -335.098541 |
| ethmac | 108/7378 | 109/8662 | 5.242942 |
| fifo | 35/779 | 35/779 | -0.149965 |
| s298 | 0/0 | 0/0 | 1.402484 |
| s344 | 0/0 | 0/0 | 1.305427 |
| s386 | 0/0 | 0/0 | 0.948106 |
| s400 | 0/0 | 0/0 | 1.357375 |
| s510 | 0/0 | 0/0 | 1.174511 |

SPI and the five ISCAS designs have zero reported cap/slew violations. UART, dynamic_node, AES, JPEG and ETHMAC and FIFO still require electrical repair.

JPEG ena: 7158.097656 fF load against modeled BUF_X1 limit 60.653706 fF; the worst data path now starts at ena and has -335.098541 ns slack. AES ld similarly loads the modeled input driver with 267.133942 fF. Severe overloading means these numeric timings must not be accepted as characterized operating points. Input buffering and distribution must be addressed without tuning the profile to hide failures.

ETHMAC coverage warning names wb_rst_i; FIFO warnings name rrst_n and wrst_n. These ports have explicit existing reset false paths. Their electrical loads remain relevant even though reset timing is excluded.

The worst reported max metric is the minimum across the path groups printed by report_checks, including asynchronous checks when present; it is not a regenerated data-endpoint label. Full endpoint and equivalence validation is required after repair.

Input files matched recorded SHA-256 hashes after the audit. Per-case run.tcl and run.log preserve commands and full reports. Reproduce using python3 scripts/audit_benchmark_profile.py from the repository.
