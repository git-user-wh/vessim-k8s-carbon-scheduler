FROM python:3.11-slim

WORKDIR /app

# Install Vessim
RUN pip install --no-cache-dir vessim



# -------------------------
# Smoke test
# -------------------------
CMD ["python", "-c", "import vessim; print('Vessim OK')"]

