import logging
import os
from contextlib import asynccontextmanager
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field


@asynccontextmanager
async def lifespan(app):
    path = Path(os.getenv("MODEL_PATH", "/app/models/model.joblib"))
    app.state.model = None
    try:
        version = sha256(path.read_bytes()).hexdigest()[:12]
        model = joblib.load(path)
        if model.classes_.tolist() != [0, 1] or list(model.feature_names_in_) != [
            "DepHour", "IsWeekend"
        ]:
            raise ValueError("Unexpected model schema")
        app.state.version = version
        app.state.model = model
    except Exception:
        logging.getLogger(__name__).exception("Could not load model from %s", path)
    yield


app = FastAPI(lifespan=lifespan)


class Flight(BaseModel):
    DepHour: int = Field(strict=True, ge=0, le=23)
    IsWeekend: int = Field(strict=True, ge=0, le=1)


@app.get("/healthz")
def health():
    return {"status": "ok"}


@app.get("/readyz")
def ready():
    if app.state.model is None:
        raise HTTPException(503, "Model unavailable")
    return {"status": "ready"}


@app.post("/predict")
def predict(flight: Flight):
    ready()
    frame = pd.DataFrame([flight.model_dump()])
    return {
        "delay_probability": float(app.state.model.predict_proba(frame)[0, 1]),
        "model_version": app.state.version,
        "request_id": str(uuid4()),
    }
