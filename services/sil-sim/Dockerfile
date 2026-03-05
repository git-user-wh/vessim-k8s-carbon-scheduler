FROM python:3.12-slim
WORKDIR /app
RUN pip install vessim requests uvicorn fastapi prometheus-client pymysql cryptography
COPY app.py .
CMD ["python", "-u", "app.py"]
