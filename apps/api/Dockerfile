FROM python:3.12-slim AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN addgroup --system appgroup && adduser --system --ingroup appgroup appuser

COPY packages/ai-engine /app/packages/ai-engine
COPY apps/api /app/apps/api

RUN pip install --upgrade pip \
    && pip install /app/packages/ai-engine /app/apps/api

WORKDIR /app/apps/api
USER appuser

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
