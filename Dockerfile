FROM python:3.12-slim AS base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements-runtime.txt .
RUN pip install --no-cache-dir -r requirements-runtime.txt

FROM base AS quality
RUN pip install --no-cache-dir ruff==0.17.6 pytest==8.4.0 httpx==0.28.1
COPY . .
RUN ruff check . && python -m pytest -q && python src/validate_data.py data/flights_sample.csv data/contract.json && python -m src.build_model

FROM base AS runtime
RUN groupadd -g 10001 app && useradd --no-create-home -u 10001 -g app app
COPY --chmod=0555 --from=quality /app/models/model.joblib models/model.joblib
COPY --chmod=0555 --from=quality /app/src/app.py src/app.py
USER 10001:10001
EXPOSE 8080
HEALTHCHECK --interval=3s --timeout=2s --start-period=10s CMD ["python","-c","import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/readyz', timeout=1)"]
CMD ["uvicorn","src.app:app","--host","0.0.0.0","--port","8080"]
