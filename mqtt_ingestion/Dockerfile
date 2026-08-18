FROM python:3.11-slim

WORKDIR /app

# Copy the requirements file and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the simulator script
COPY simulate_gateway.py .

# Run the application
CMD ["python", "simulate_gateway.py"]
