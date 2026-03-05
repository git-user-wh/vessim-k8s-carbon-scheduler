FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

#Debug ding kann weg
#RUN apt-get update && apt-get install -y --no-install-recommends \
#    ca-certificates \
#  && rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

COPY simulation.py /app/simulation.py
COPY conf/ /app/conf/

ENTRYPOINT ["python", "/app/simulation.py"]

