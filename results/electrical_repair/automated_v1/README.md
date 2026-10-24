# Automated repair experiments

Run from WSL: python3 /home/rahul/fyp/scripts/run_repair_batch.py

Scope: nine new independent candidates (FIFO, SPI, five ISCAS designs, JPEG, ETHMAC). Existing GCD/UART/dynamic_node/AES candidates and all original ML datasets remain separate. AES setup-repair validation was verified before starting this batch.

The runner saves each stage's commands and logs, checks subprocess errors, records input hashes, and resumes completed stages. It requires equivalence and identical data-endpoint identities before writing validation.json. Electrical violations and negative reported maximum slack remain visible, rather than changing constraints. Completion markers mean the tool stage ran successfully, not that the design passed signoff. Results are typical-corner, ideal-clock, placement-RC experiments; minimum I/O constraints remain incomplete for FIFO/ETHMAC.

Initial equivalence failures on asynchronous-reset ISCAS designs were resolved separately with clk2fflogic, opt_clean, and equiv_simple -seq 3. The alternative scripts, full proof logs, and validation_global_clock.json are preserved per design. This transformation assumes negative hold time for asynchronous FF inputs at reset-release/clock coincidence, as documented by installed Yosys help. Original failures remain for traceability. The batch summary retains those original failures; reviewed_status.json is a manually refreshed snapshot incorporating successful alternate proofs. The default runner does not yet retry this alternative automatically.

Current reviewed status (2026-10-24): FIFO, JPEG and ETHMAC have now passed their alternate proofs and final checks. The authoritative complete 13-design checkpoint is data/repaired_v1/manifest.json; reviewed_status.json records accepted outcomes for this batch. Earlier summary.json files and failed/interrupted logs are historical evidence, not the final acceptance status. Repaired feature generation and ML retraining remain pending.
