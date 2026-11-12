# SlackSense AI frontend

Next.js App Router frontend prototype for a GraphSAGE-based VLSI timing slack prediction research project.

## Requirements
- Node.js 20.9 or newer
- npm

## Setup
Extract this folder as `frontend` inside your existing research project. Open a terminal in `frontend` and run:

```bash
npm install
npm run dev
```

Open http://localhost:3000.

## Pages
- `/` Home
- `/diagnose` Diagnosis UI prototype
- `/showcase` Partial seed-42 comparison
- `/about` Research overview

## Important
The diagnosis page is frontend-only. It does not execute the Python model. FastAPI inference and validated graph input processing must be implemented before enabling real diagnosis.

Showcase seed-42 sample MAE (ns): s298 GNN 0.1413 / XGBoost 0.1527; AES 0.1280 / 0.0862; dynamic_node 0.2709 / 0.1649. These are partial results, not aggregate evaluation metrics.
