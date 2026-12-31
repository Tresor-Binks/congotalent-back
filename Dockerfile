FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app
RUN useradd --system app && mkdir /data && chown app /data
USER app
EXPOSE 8000
# Applique les migrations, prépare les listes de référence puis démarre le serveur.
CMD ["sh", "-c", "alembic upgrade head && python -m app.cli init && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*'"]
