
FROM python:3.10-slim

WORKDIR /app

COPY fetch_data /app/fetch_data
COPY fetch_data/requirements.txt /app/fetch_data/requirements.txt
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    python3-dev \
    gcc 

RUN pip install --no-cache-dir --default-timeout=100 -r /app/fetch_data/requirements.txt
RUN python -m nltk.downloader stopwords



CMD ["python", "/app/fetch_data/main.py"]
