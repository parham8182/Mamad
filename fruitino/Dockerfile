FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    FRUITINO_DB=/app/data/fruitino.sqlite3

WORKDIR /app
COPY . /app
RUN mkdir -p /app/data \
    && useradd --create-home --uid 10001 fruitino \
    && chown -R fruitino:fruitino /app
USER fruitino

CMD ["python", "main.py"]
