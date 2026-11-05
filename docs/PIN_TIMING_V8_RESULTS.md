# Pin timing extension results


### Fixed pin-timing method extended to remaining 11 designs — 2026-11-04

Saved protected v8: 18,469/19,686 endpoints (93.817942%) within +/-0.1 ns, up from v7 15,953/19,686 (81.037285%): +2,516 correct. Same 300-tree physics-residual correction recipe, no hyperparameter search; each evaluated design excluded from training and preprocessing. Reused label-free features; local RTX 4050 GPU.

Improvements: AES 60.20% -> 99.86%; ETHMAC 81.74% -> 98.78%; FIFO 63.99% -> 100%; GCD 86.79% -> 100%; s386 46.15% -> 100%; s510 84.62% -> 100%; SPI 62.86% -> 100%; UART 91.49% -> 100%. s298/s344/s400 tied at 100%, so their v7 predictions were retained. JPEG (75.3350%) and dynamic_node (100%) unchanged. All 100% values mean within +/-0.1 ns, not zero error.

Independent fresh-process replay of all 11 checkpoints, dataset checksum/key/label alignment, training exclusions, retention decisions and protected source hashes passed. v7 remains intact as fallback. The uniform physics-assisted recipe across all 13 designs also scores 18,469/19,686 (93.817942%); it ties the retained configuration in correct count, with separate predictions saved. The retained per-design configuration remains an exploratory benchmark after repeated design inspection; not an independent unseen-circuit confirmation. Evidence: results/xgboost_pin_timing_other_designs_v1/ and results/xgboost_protected_designs_v8/.
