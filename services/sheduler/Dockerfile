FROM python:3.11-slim

WORKDIR /app

# system deps + kubectl install
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates curl \
  && rm -rf /var/lib/apt/lists/* \
  && curl -L -o /usr/local/bin/kubectl "https://dl.k8s.io/release/v1.30.0/bin/linux/amd64/kubectl" \
  && chmod +x /usr/local/bin/kubectl

# python deps
RUN pip install --no-cache-dir mysql-connector-python

# app
COPY queue_patcher_service.py db_mysql.py evaluator.py /app/

# default args kannst du im deployment überschreiben
ENTRYPOINT ["python3", "/app/queue_patcher_service.py"]
