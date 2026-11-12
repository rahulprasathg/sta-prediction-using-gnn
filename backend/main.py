import logging
import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from .inference import run_diagnosis, available_models

app = FastAPI(title="SlackSense AI API", version="0.2.0")
origins = [
    x.strip() for x in os.getenv(
        "FRONTEND_ORIGIN",
        "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",") if x.strip()
]
app.add_middleware(
    CORSMiddleware, allow_origins=origins,
    allow_credentials=False, allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

class DiagnoseRequest(BaseModel):
    design: str = Field(default="s298", pattern=r"^[A-Za-z0-9_-]+$")
    seed: int = 42

@app.get("/")
def root():
    return {"name": "SlackSense AI API", "status": "running",
            "mode": "research-prototype"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.get("/api/models")
def models():
    return {"models": available_models()}

@app.post("/api/diagnose")
def diagnose(request: DiagnoseRequest):
    try:
        return run_diagnosis(request.design, request.seed)
    except FileNotFoundError as exc:
        raise HTTPException(404, "Required model or dataset file is missing.") from exc
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except Exception as exc:
        logging.exception("Diagnosis failed")
        raise HTTPException(500, "Diagnosis failed. Check backend logs.") from exc
