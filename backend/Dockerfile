
FROM python:3.10-slim

WORKDIR /app

COPY backend /app/backend
COPY static /app/static
COPY backend/requirements.txt /app/backend/requirements.txt

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    python3-dev \
    gcc
RUN pip install --no-cache-dir --default-timeout=100 -r /app/backend/requirements.txt

# API runing on Port:8000 
EXPOSE 8000

CMD ["uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8000"]
