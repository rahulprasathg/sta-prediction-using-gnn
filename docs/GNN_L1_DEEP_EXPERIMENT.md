> Completed and verified:39models replayed,156artifact hashes checked. Pooled accuracy53.7743%, a4.3296percentage-point regression versus L1. Not promoted. Final metrics in results/gnn_l1_deep_comparison.json. Launch notes below are historical.

# Six-layer standalone L1 GNN

Single change from best L1: message-passing depth3 to6, width64 unchanged. Keep endpoint skip embedding, register boundaries, path proxies, output offset, train-only preprocessing, absolute-error loss, Adam without L2, original cosine schedule and final checkpoint selection. Fixed13whole-design holdouts,seeds42/43/44,200epochs,4CPUthreads. Output results/gnn_l1_deep_v1. Preserve prior experiments; freeze source on launch.

Label-independent graph diagnosis on the12training designs excludingAES:18,995endpoints;97.2782% have a longest register-bounded upstream path over3edges,89.1077% over6edges,maximum32. Existing path proxies summarize longer paths, so this does not prove missing information or guarantee improvement. Six layers test additional learned upstream context without adding labels/features. Depth6 is fixed before evaluation. Longer paths remain beyond learned receptive field; additional depth may oversmooth and regress.

Primary comparator L1 pooled58.1038978631%(SD1.34965). Require all39runs, replay/hashes/source checks, aligned endpointlabels/train splits; compare perseed macro/pooled MAE,RMSE,within100ps,means/sampleSD,perdesign and pp/relative changes against L1,decay,offset,balanced,path. No threshold widening,partialpromotion,bestseed selection or treehybrid. Fresh-design confirmation required after exploratory reuse.

Validation passed: six convolution layers,65,025parameters,full training epoch with finite gradients and691endpoint model/preprocessing serialization replay. Full training NOT started. Run .venv/Scripts/python.exe scripts/train_gnn_l1_deep.py after checking for existing jobs. Never duplicate jobs; wrapper/runtime onejob.

