FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/src \
    DATABASE_ROOT=/app/database

COPY services/api/requirements.txt ./requirements-api.txt
COPY services/crawler/requirements.txt ./requirements-crawler.txt
RUN pip install --no-cache-dir -r requirements-api.txt -r requirements-crawler.txt

COPY services/api/src/dondream_api ./src/dondream_api
COPY services/crawler/src/dondream_crawler ./src/dondream_crawler
COPY database ./database

EXPOSE 8000
CMD ["sh", "-c", "python -m dondream_api.migrations && exec uvicorn dondream_api.main:app --host 0.0.0.0 --port 8000 --proxy-headers"]
