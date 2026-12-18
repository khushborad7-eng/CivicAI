FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app:/app/backend

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    libgl1 \
    libglib2.0-0 \
    ffmpeg \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements-core.txt /app/backend/requirements-core.txt
COPY backend/requirements.txt /app/backend/requirements.txt

ARG INSTALL_FULL_AI=true
RUN pip install --no-cache-dir --upgrade pip && \
    if [ "$INSTALL_FULL_AI" = "true" ]; then \
      pip install --no-cache-dir -r /app/backend/requirements.txt; \
    else \
      pip install --no-cache-dir -r /app/backend/requirements-core.txt; \
    fi

COPY backend /app/backend
COPY ai_models /app/ai_models
COPY scripts /app/scripts
RUN mkdir -p /app/uploads

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--app-dir", "/app/backend"]
