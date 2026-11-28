# OpenPulse AI - Portal unificado (FastAPI, licencias MIT/BSD/Apache)
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY app/ /app/

EXPOSE 8000
# --proxy-headers: respeta X-Forwarded-Proto de Caddy para armar bien las URLs https de SSO
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
