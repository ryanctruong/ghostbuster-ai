FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt ./
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY app.py config.py ./
COPY services/ ./services/
COPY integrations/ ./integrations/
COPY db/ ./db/
COPY utils/ ./utils/
COPY resources/ ./resources/

USER 10001
EXPOSE 8080
CMD ["sh", "-c", "exec gunicorn --bind \"0.0.0.0:${PORT:-8080}\" --workers 1 --threads 1 --timeout 600 app:app"]
