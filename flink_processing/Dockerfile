FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy model from the ml_model context (we will build docker image from parent directory or copy the model first)
COPY random_forest_model.pkl .

COPY job_telemetry_enrichment.py .

CMD ["python", "-u", "job_telemetry_enrichment.py"]
