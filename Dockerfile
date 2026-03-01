# ============================================================
# NEXUS — Supply Chain Intelligence Platform
# Multi-stage Docker Build
# ============================================================

FROM python:3.12-slim AS base

# Prevent Python from writing .pyc and enable unbuffered output
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# System deps for Azure Speech SDK and general build tools
RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential \
        libssl-dev \
        libasound2 \
        wget \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# ── Dependencies ──────────────────────────────────────────
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# ── Application Code ─────────────────────────────────────
COPY . .

# Remove virtual-env folder and cache if accidentally copied
RUN rm -rf nexus/ __pycache__/

# ── Runtime ──────────────────────────────────────────────
EXPOSE 5000

# Health check — hit the KPIs endpoint
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:5000/api/dashboard/kpis')" || exit 1

# Start with eventlet-based SocketIO server
CMD ["python", "app.py"]
