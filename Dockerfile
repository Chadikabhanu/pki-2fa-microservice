# ------------------------------------------------------------
# Stage 1: Builder - build Python wheels for faster image
# ------------------------------------------------------------
FROM python:3.11-slim AS builder

WORKDIR /wheels
COPY requirements.txt .

RUN apt-get update && apt-get install -y --no-install-recommends build-essential \
    && pip wheel --no-cache-dir -r requirements.txt -w /wheels \
    && apt-get purge -y build-essential \
    && rm -rf /var/lib/apt/lists/*


# ------------------------------------------------------------
# Stage 2: Runtime - lightweight container with cron + FastAPI
# ------------------------------------------------------------
FROM python:3.11-slim

# Environment
ENV TZ=UTC
ENV DATA_DIR=/data
ENV CRON_DIR=/cron

WORKDIR /app

# Install cron + timezone data
RUN apt-get update && apt-get install -y --no-install-recommends cron tzdata \
    && ln -snf /usr/share/zoneinfo/UTC /etc/localtime \
    && echo UTC > /etc/timezone \
    && rm -rf /var/lib/apt/lists/*

# Install dependencies from wheels
COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir -r /wheels/requirements.txt

# Copy app code and keys
COPY app /app/app
COPY scripts /app/scripts
COPY student_private.pem student_public.pem instructor_public.pem /app/

# Copy cron job definition (must be LF line endings)
COPY cron/2fa-cron /etc/cron.d/2fa-cron

# Permissions so cron will read it
RUN chmod 0644 /etc/cron.d/2fa-cron

# Create directories for persistent data
RUN mkdir -p /data /cron && chmod 0755 /data /cron

# Expose API port
EXPOSE 8080

# Start cron and API
CMD ["sh", "-c", "cron && uvicorn app.main:app --host 0.0.0.0 --port 8080"]
