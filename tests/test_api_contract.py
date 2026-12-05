from hashlib import sha256
from uuid import UUID

import joblib
import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sklearn.tree import DecisionTreeClassifier

from src.app import app

VALID = {"dep_hour": 9, "is_weekend": 0}


@pytest.fixture
def client(tmp_path, monkeypatch):
    model = DecisionTreeClassifier(random_state=42)
    model.fit(pd.DataFrame({"DepHour": [9, 23], "IsWeekend": [0, 1]}), [0, 1])
    path = tmp_path / "model.joblib"
    joblib.dump(model, path)
    monkeypatch.setenv("MODEL_PATH", str(path))
    with TestClient(app) as session:
        yield session, sha256(path.read_bytes()).hexdigest()[:12]


def test_prediction(client):
    session, version = client
    result = session.post("/predict", json=VALID, headers={"X-Request-ID": "lr7-test"})
    assert result.status_code == 200
    body = result.json()
    assert 0 <= body["delay_probability"] <= 1
    assert body["threshold"] == 0.5
    assert body["delayed"] == (body["delay_probability"] >= body["threshold"])
    assert body["model_version"] == version
    assert body["request_id"] == result.headers["X-Request-ID"] == "lr7-test"
    assert session.get("/readyz").status_code == 200
    assert "flight_api_requests_total" in session.get("/metrics").text


@pytest.mark.parametrize(
    ("payload", "field"),
    [
        ({**VALID, "dep_hour": 24}, "dep_hour"),
        ({"dep_hour": 9}, "is_weekend"),
        ({**VALID, "ArrDelay": 15}, "ArrDelay"),
        ({**VALID, "dep_hour": "9"}, "dep_hour"),
        ({**VALID, "dep_hour": 9.0}, "dep_hour"),
        ({**VALID, "is_weekend": True}, "is_weekend"),
    ],
    ids=["range", "missing", "future-field", "string-hour", "float-hour", "boolean"],
)
def test_rejects_invalid(client, payload, field):
    session, _ = client
    result = session.post("/predict", json=payload)
    body = result.json()
    assert result.status_code == 422
    assert body["error_code"] == "validation_error"
    assert body["details"][0]["location"] == ["body", field]
    assert UUID(body["request_id"]).version == 4
    assert body["request_id"] == result.headers["X-Request-ID"]


def test_missing_model(tmp_path, monkeypatch):
    monkeypatch.setenv("MODEL_PATH", str(tmp_path / "missing"))
    with TestClient(app) as session:
        assert session.get("/healthz").status_code == 200
        for result in (session.get("/readyz"), session.post("/predict", json=VALID)):
            assert result.status_code == 503
            assert result.json()["error_code"] == "not_ready"
            assert result.json()["request_id"] == result.headers["X-Request-ID"]


def test_openapi_contract():
    schema = app.openapi()
    assert schema["info"]["version"] == "0.3.0"
    post = schema["paths"]["/predict"]["post"]
    prefix = "#/components/schemas/"

    def reference(item):
        return item["content"]["application/json"]["schema"]["$ref"]

    assert reference(post["requestBody"]) == prefix + "PredictionRequest"
    request = schema["components"]["schemas"]["PredictionRequest"]
    assert set(request["required"]) == set(VALID)
    assert request["additionalProperties"] is False
    for status, name in [
        ("200", "PredictionResponse"),
        ("422", "ErrorResponse"),
        ("503", "ErrorResponse"),
    ]:
        assert reference(post["responses"][status]) == prefix + name
