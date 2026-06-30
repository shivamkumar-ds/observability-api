import time
import uuid
from collections import deque

from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse
from prometheus_client import Counter, CONTENT_TYPE_LATEST, generate_latest

app = FastAPI()

EMAIL = "24f2006261@ds.study.iitm.ac.in"
START_TIME = time.time()

REQUEST_COUNTER = Counter("http_requests_total", "Total HTTP requests received")

LOG_BUFFER = deque(maxlen=1000)


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    request_id = str(uuid.uuid4())
    REQUEST_COUNTER.inc()

    response = await call_next(request)

    LOG_BUFFER.append(
        {
            "level": "info",
            "ts": time.time(),
            "path": request.url.path,
            "request_id": request_id,
            "method": request.method,
            "status_code": response.status_code,
        }
    )

    response.headers["X-Request-ID"] = request_id
    return response


@app.get("/work")
async def work(n: int = 1):
    total = 0
    for i in range(max(n, 0)):
        total += i
    return {"email": EMAIL, "done": n}


@app.get("/metrics")
async def metrics():
    return PlainTextResponse(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/healthz")
async def healthz():
    uptime = max(time.time() - START_TIME, 0.0)
    return {"status": "ok", "uptime_s": uptime}


@app.get("/logs/tail")
async def logs_tail(limit: int = 10):
    limit = max(limit, 0)
    entries = list(LOG_BUFFER)[-limit:] if limit > 0 else []
    return entries


@app.get("/")
async def root():
    return {"status": "ok"}
