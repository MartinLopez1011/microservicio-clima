import json
import logging
import os
import sys
import time
import uuid
from datetime import UTC, datetime

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

APP_VERSION = os.getenv("APP_VERSION", "local")


class JsonFormatter(logging.Formatter):
    """Formatea logs de aplicación en JSON estructurado para Loki / CloudWatch."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(UTC).isoformat(),
            "level": record.levelname,
            "service": "api-clima",
            "version": APP_VERSION,
            "message": record.getMessage(),
        }
        extra_fields = getattr(record, "extra_fields", None)
        if isinstance(extra_fields, dict):
            payload.update(extra_fields)
        return json.dumps(payload, ensure_ascii=False)


logger = logging.getLogger("api_clima")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)
logger.propagate = False

app = FastAPI(title="Microservicio Clima", version=APP_VERSION)

# Hotfix: Habilitar CORS para evitar bloqueos
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def structured_logging_middleware(request: Request, call_next):
    """Propaga X-Request-ID y emite logs JSON estructurados por cada solicitud."""
    request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    response.headers["X-Request-ID"] = request_id

    level = logging.ERROR if response.status_code >= 500 else logging.INFO
    logger.log(
        level,
        "http_request",
        extra={
            "extra_fields": {
                "request_id": request_id,
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            }
        },
    )
    return response


# Instrumentación Prometheus en /metrics
Instrumentator().instrument(app).expose(app, endpoint="/metrics")


@app.get("/health")
def health_check():
    return {"status": "ok", "version": APP_VERSION}


@app.get("/weather")
def get_weather():
    return {
        "location": "Valparaíso",
        "temperature": 18,
        "status": "Soleado",
        "wind_speed_kmh": 12,
    }


@app.get("/error-test")
def error_test():
    raise HTTPException(
        status_code=500,
        detail="Error simulado para validación de métricas 5xx",
    )