import logging
import os
import re
from contextlib import asynccontextmanager
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from uuid import uuid4

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)
THRESHOLD = 0.5


class PredictionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    dep_hour: int = Field(ge=0, le=23, examples=[9])
    is_weekend: int = Field(ge=0, le=1, examples=[0])


class PredictionResponse(BaseModel):
    delay_probability: float = Field(ge=0, le=1)
    delayed: bool
    threshold: float = Field(ge=0, le=1)
    model_version: str = Field(min_length=1)
    request_id: str = Field(min_length=1)


class ErrorDetail(BaseModel):
    location: list[str | int]
    message: str
    error_type: str


class ErrorResponse(BaseModel):
    error_code: str
    message: str
    request_id: str
    details: list[ErrorDetail] = Field(default_factory=list)


@asynccontextmanager
async def lifespan(app):
    path = Path(os.getenv("MODEL_PATH", "/app/models/model.joblib"))
    app.state.model = None
    try:
        model_bytes = path.read_bytes()
    except FileNotFoundError:
        logger.warning("Model missing at %s", path)
    else:
        model = joblib.load(BytesIO(model_bytes))
        if model.classes_.tolist() != [0, 1] or list(model.feature_names_in_) != [
            "DepHour",
            "IsWeekend",
        ]:
            raise ValueError("Unexpected model schema")
        app.state.version = sha256(model_bytes).hexdigest()[:12]
        app.state.model = model
    app.state.requests = 0
    yield


app = FastAPI(title="Flight Delay API", version="0.3.0", lifespan=lifespan)


def error_response(request, status, code, message, details=()):
    body = ErrorResponse(
        error_code=code,
        message=message,
        request_id=request.state.request_id,
        details=list(details),
    )
    return JSONResponse(body.model_dump(), status_code=status)


@app.middleware("http")
async def track_request(request: Request, call_next):
    supplied = request.headers.get("X-Request-ID", "")
    request.state.request_id = (
        supplied if re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", supplied) else str(uuid4())
    )
    app.state.requests += 1
    try:
        response = await call_next(request)
    except Exception:
        logger.exception("Unhandled error for request %s", request.state.request_id)
        response = error_response(
            request, 500, "internal_error", "Internal server error"
        )
    response.headers["X-Request-ID"] = request.state.request_id
    return response


@app.exception_handler(RequestValidationError)
async def invalid_input(request: Request, exc: RequestValidationError):
    details = [
        ErrorDetail(location=e["loc"], message=e["msg"], error_type=e["type"])
        for e in exc.errors()
    ]
    return error_response(request, 422, "validation_error", "Invalid request", details)


@app.exception_handler(StarletteHTTPException)
async def http_error(request: Request, exc: StarletteHTTPException):
    code = {404: "not_found", 503: "not_ready"}.get(exc.status_code, "http_error")
    response = error_response(request, exc.status_code, code, str(exc.detail))
    response.headers.update(exc.headers or {})
    return response


@app.get("/healthz")
def health():
    return {"status": "ok"}


@app.get("/readyz", responses={503: {"model": ErrorResponse}})
def ready():
    if app.state.model is None:
        raise HTTPException(503, "Model unavailable")
    return {"status": "ready"}


@app.get("/metrics", response_class=PlainTextResponse)
def metrics():
    return f"# TYPE flight_api_requests_total counter\nflight_api_requests_total {app.state.requests}\n"


@app.post(
    "/predict",
    response_model=PredictionResponse,
    responses={422: {"model": ErrorResponse}, 503: {"model": ErrorResponse}},
)
def predict(flight: PredictionRequest, request: Request):
    ready()
    frame = pd.DataFrame([{"DepHour": flight.dep_hour, "IsWeekend": flight.is_weekend}])
    probability = float(app.state.model.predict_proba(frame)[0, 1])
    return PredictionResponse(
        delay_probability=probability,
        delayed=probability >= THRESHOLD,
        threshold=THRESHOLD,
        model_version=app.state.version,
        request_id=request.state.request_id,
    )
