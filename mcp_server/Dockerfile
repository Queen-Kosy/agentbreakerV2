FROM python:3.11-slim

WORKDIR /app

RUN adduser --disabled-password --gecos '' appuser

COPY mcp_server/requirements.txt .
COPY wheels/ ./wheels/

RUN pip install --no-cache-dir --no-index --find-links=./wheels -r requirements.txt

COPY mcp_server/server.py .

RUN mkdir -p /app/data && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

CMD ["python", "server.py"]
