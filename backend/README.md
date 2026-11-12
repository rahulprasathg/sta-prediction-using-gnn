# SlackSense AI backend

## Placement
Copy this `backend` folder into the root of your existing repository, beside `scripts`, `data`, `results`, and `frontend`.

Expected structure:
```
sta-prediction-using-gnn-main/
├── backend/
│   ├── main.py
│   ├── inference.py
│   ├── requirements.txt
│   └── models/seed_42/s298/
│       ├── model.pt
│       └── preprocessing.joblib
├── scripts/gnn_model.py
├── scripts/gnn_data.py
├── data/gnn_repaired_v1/
└── frontend/
```

## Copy model files
Copy `model.pt` and `preprocessing.joblib` from:
`results/gnn_cpu_experiments/seed_42/s298/`
to:
`backend/models/seed_42/s298/`

Do not move the original `scripts` or `data` folders.

## Run locally on Windows
From the repository root, activate your existing Python 3.11 `.venv`, then run:
```
python -m pip install -r backend\requirements.txt
python -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8000
```
Open http://127.0.0.1:8000/docs, select POST `/api/diagnose`, click Try it out, and submit:
```
{"design":"s298"}
```

## Scope and limitations
- This starter endpoint accepts a design name, not arbitrary netlist uploads.
- It reuses the exact graph loader, tensorizer and GraphSAGE implementation from `scripts`.
- The checkpoint is seed 42 with s298 held out. s298 is its intended held-out evaluation. Other dataset designs can be selected for exploratory inspection but are not validated holdout predictions for this checkpoint.
- It returns predicted slack only, not actual STA slack or signoff results.
- Negative predicted slack is only a potential violation; validate with a proper STA/signoff flow.
- Test locally before deploying. The deployment repository must include backend, scripts, required data and model artifacts. Check hosting memory limits before selecting a plan.
