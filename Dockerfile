# Builder stage: build wheels
FROM python:3.11-slim AS builder
WORKDIR /wheels
COPY requirements.txt .
RUN apt-get update && apt-get install -y --no-install-recommends build-essential \
 && pip wheel --no-cache-dir -r requirements.txt -w /wheels \
 && apt-get purge -y build-essential && rm -rf /var/lib/apt/lists/*

# Runtime
FROM python:3.11-slim
ENV TZ=UTC
ENV DATA_DIR=/data CRON_DIR=/cron
WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends cron tzdata \
 && ln -snf /usr/share/zoneinfo/UTC /etc/localtime && echo UTC > /etc/timezone \
 && rm -rf /var/lib/apt/lists/*

COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir /wheels/*

COPY app /app/app
COPY scripts /app/scripts
COPY cron/2fa-cron /etc/cron.d/2fa-cron
COPY student_private.pem student_public.pem instructor_public.pem /app/

RUN chmod 0644 /etc/cron.d/2fa-cron && crontab /etc/cron.d/2fa-cron
RUN mkdir -p /data /cron && chmod 0755 /data /cron

EXPOSE 8080

CMD ["sh", "-c", "cron && uvicorn app.main:app --host 0.0.0.0 --port 8080"]
