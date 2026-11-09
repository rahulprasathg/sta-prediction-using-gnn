# Fixed LeakyReLU L1 ablation

Only change from best three-layer width64 L1: replace ReLU with LeakyReLU negative slope0.01 at input,graph layers and hidden prediction head. Same initialization shapes,loss,targets,preprocessing,register boundaries,skipembedding,optimizer andcosine schedule. Fixed13holdouts×seeds42/43/44,200epochs,4CPUthreads. Output results/gnn_l1_leaky_v1. New source gnn_leaky_model.py is included in runner source hashes.

Training-only seed42/AES-model diagnostic across its12training designs:5of64 final convolution units and8of64 head units were never positive. Input and first two graph layers had none. A negative slope tests whether retaining gradient through these units helps; inactive units do not by themselves establish a defect or explain generalization. Slope0.01 is fixed before evaluation. No held-out selection.

Mixed-loss predecessor completed39runs:56.9660%(SD2.29054), -1.1379percentage points/-1.9583%relative versusL1.39models replayed,156artifact hashes and source hashes verified;labels/endpoints/train splits aligned. Reject mixed loss; retain58.1039%baseline. Full mixed metrics results/gnn_l1_mixed_comparison.json.

Validation passed: negative-slope gradient, identical initial weights to the ReLU control, a full training epoch with finite gradients, and serialized model/preprocessing replay on 691 AES endpoints. No training job was active at the process check.

Full leaky training NOT started. Require all39,aligned perseedmacro/pooled MAE/RMSE/within100ps,mean/sampleSD,perdesign/pp/relativechanges versusL1 and allpredecessors. Replay/hashverify beforepromotion. Reusedholdouts needfreshdesignconfirmation. No tolerancewidening,treehybrid,bestseedselection orpartialpromotion. Freeze source afterlaunch.

