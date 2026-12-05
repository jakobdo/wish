FROM node:24-bookworm-slim AS frontend
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.13-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update \
    && apt-get install -y --no-install-recommends nginx supervisor \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --no-create-home --uid 10001 wish
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY manage.py .
COPY config/ config/
COPY wishes/ wishes/
COPY deploy/nginx.conf deploy/supervisord.conf deploy/smoke.py deploy/
COPY --from=frontend /app/frontend/dist/ /app/frontend/
USER wish
EXPOSE 8000
CMD ["sh", "-ec", "python manage.py migrate --noinput && exec supervisord -c /app/deploy/supervisord.conf"]
