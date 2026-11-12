# Completed L1 GNN evaluation

All39runs completed:13whole-designholdouts,seeds42/43/44,200epochs,4CPUthreads. Independent verification replayed39models,verified156artifact hashes and training source hashes,checked12training-design splits and aligned endpoint identities/labels across baselines.

L1 pooled within100ps58.1039%(sampleSD1.34965), versus decay53.5812%: +4.5227percentage points/+8.4408%relative. Macro accuracy50.0604%(SD2.24415), versus decay41.1972%. Pooled MAE0.178458ns improves from0.183539ns, but pooled RMSE0.302611ns worsens slightly from0.300826ns. Macro MAE0.158060ns and RMSE0.206192ns. Promote L1 on primary accuracy; retain all predecessors and disclose per-design regressions.

Full perseed macro/pooled metrics,mean/sampleSD and perdesign changes are in results/gnn_l1_comparison.json; reproducible analyzer scripts/analyze_gnn_l1.py. No bestseed selection,tolerance widening,treeblending or held-out early stopping. Repeated exploratory use requires fresh-design confirmation.

No next candidate is launched. Publication and remote hash verification are part of this handoff.

