FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN addgroup --system worker && adduser --system --ingroup worker worker

COPY packages/ai-engine /app/packages/ai-engine
COPY apps/worker /app/apps/worker

RUN pip install --upgrade pip \
    && pip install /app/packages/ai-engine /app/apps/worker

WORKDIR /app/apps/worker
USER worker

CMD ["arq", "worker.main.WorkerSettings"]
