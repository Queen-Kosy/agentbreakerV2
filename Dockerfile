FROM python:3.11-slim

WORKDIR /app

RUN adduser --disabled-password --gecos '' appuser

COPY requirements.txt .
COPY wheels/ ./wheels/

# Install from pre-downloaded wheels — no internet needed
RUN pip install --no-cache-dir --no-index --find-links=./wheels -r requirements.txt

COPY app.py .
COPY logger.py .
COPY agents/ ./agents/
COPY tools/ ./tools/
COPY data/ ./data/
COPY templates/ ./templates/

RUN mkdir -p uploads && chown -R appuser:appuser /app

USER appuser

EXPOSE 5000

CMD ["python", "app.py"]
