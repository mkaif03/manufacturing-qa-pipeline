# Manufacturing QA Intelligence Pipeline 🏭

An end-to-end, real-time data streaming and machine learning pipeline for monitoring manufacturing quality assurance (QA). 

This project simulates IoT sensors on a factory floor, streams the data through a message broker, processes it in real-time to detect defects using a Machine Learning model, stores it in a time-series database, and visualizes it all on a premium, Role-Based Access Control (RBAC) web dashboard.

---

## 🏗️ Architecture

The system is built on a microservices architecture, fully containerized and orchestrated via Kubernetes.

1. **IoT Gateway Simulator (`simulate_gateway.py`)**: Simulates machines generating telemetry data (temperature, pressure, vibration). Periodically injects anomalies to test the QA system.
2. **Message Broker (Mosquitto MQTT)**: Ingests the high-throughput telemetry data stream.
3. **Stream Processor (Apache Flink / Python)**: Consumes data from MQTT, runs a pre-trained **scikit-learn** model (`max_depth=6`, `min_samples_leaf=3`) to detect manufacturing defects in real-time, and routes the data.
4. **Time-Series Database (TimescaleDB / PostgreSQL)**: Stores raw telemetry and defect records optimized for time-based aggregation.
5. **REST API & Dashboard (Flask / Vanilla CSS)**: A glassmorphism-styled dashboard providing live monitoring, historical trend analysis, and PDF/Excel report generation. Features secure RBAC (Admin vs. Line Worker).

---

## 🚀 Features

* **Real-time Machine Monitoring**: Live pulse indicators and metric cards showing the exact state of factory machines.
* **ML Defect Detection**: Integrated Scikit-Learn model actively predicting defects based on sensor telemetry.
* **Feature Importance Analysis**: Visual breakdown of which factors (temperature, pressure, vibration) are contributing to product defects.
* **Role-Based Access Control (RBAC)**:
  * `admin`: Full access to analytics, historical trends, and feature importance.
  * `worker`: Restricted view limited to live monitoring and report exporting.
  * Secured via `scrypt` hashed passwords and Flask session management.
* **Secure Login System**: Includes math Captcha validation and secure credential handling.
* **Automated Reporting**: Export telemetry data instantly to Excel or PDF.

---

## 🛠️ Tech Stack

* **Backend:** Python, Flask, ReportLab, Pandas
* **Streaming & ML:** Apache Flink, MQTT (Mosquitto), Scikit-Learn
* **Database:** PostgreSQL with TimescaleDB extension
* **Frontend:** HTML5, Vanilla CSS (Glassmorphism), Chart.js
* **DevOps:** Docker, Kubernetes (Minikube/Kind)

---

## 💻 Getting Started (Local Kubernetes Deployment)

### Prerequisites
* Docker Desktop
* Kubernetes cluster (e.g., Minikube, Kind, or Docker Desktop K8s enabled)
* `kubectl` CLI tool

### 1. Build the Docker Images
```bash
docker build -t flask-api:latest ./rest_api
docker build -t flink-processor:latest ./flink_processing
```

### 2. Deploy to Kubernetes
Apply the Kubernetes manifests from the `k8s/` directory:
```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/
```

### 3. Initialize the Database
Once the `timescaledb` pod is running, create the necessary tables:
```bash
# Execute the schema initialization script inside the pod
kubectl cp k8s/schema.sql manufacturing-pipeline/<timescaledb-pod-name>:/tmp/schema.sql
kubectl exec -n manufacturing-pipeline <timescaledb-pod-name> -- psql -U postgres -d postgres -f /tmp/schema.sql
```

### 4. Access the Dashboard
Port-forward the Flask API service to your local machine:
```bash
kubectl port-forward svc/flask-api-svc 30005:5000 -n manufacturing-pipeline
```
Visit `http://localhost:30005` in your browser.

**Default Credentials:**
- Admin: `admin` / `adminpass`
- Worker: `worker` / `workerpass`

### 5. Start the IoT Simulator
To see live data flowing through the dashboard, run the simulator locally (requires `paho-mqtt`):
```bash
kubectl port-forward svc/mosquitto-svc 1883:1883 -n manufacturing-pipeline
python simulate_gateway.py
```

---

## ☁️ Google Kubernetes Engine (GCP) Deployment

If you are deploying this to a free-tier GKE cluster on Google Cloud, you can use Google Cloud Shell to deploy the infrastructure in minutes:

### 1. Provision the Cluster
```bash
gcloud container clusters create qa-cluster \
  --zone us-central1-a \
  --num-nodes 2 \
  --machine-type e2-medium
```

### 2. Apply the Deployments
Because the images are hosted on Google Container Registry (GCR), you can simply apply the manifests:
```bash
kubectl create namespace manufacturing-pipeline
kubectl apply -f k8s/
```

### 3. Initialize the Cloud Database
To ensure the correct schema and foreign key relationships are set up, run the following commands to inject the SQL definitions:
```bash
kubectl exec -i deployment/timescaledb -n manufacturing-pipeline -- psql -U postgres -d postgres -c "DROP TABLE IF EXISTS machine_telemetry CASCADE;"
kubectl exec -i deployment/timescaledb -n manufacturing-pipeline -- psql -U postgres -d postgres < db_init/02_timescale_schema.sql

# Seed initial machines and batches
kubectl exec -i deployment/timescaledb -n manufacturing-pipeline -- psql -U postgres -d postgres -c "
INSERT INTO machines (id, name, model, location) VALUES 
('a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11', 'CNC Milling Machine Alpha', 'Haas VF-2', 'Zone A'),
('b0eebc99-9c0b-4ef8-bb6d-6bb9bd380a22', 'Industrial Lathe Beta', 'Mazak QTU', 'Zone B')
ON CONFLICT (id) DO NOTHING;

INSERT INTO production_batches (id, machine_id, batch_number, start_time, status) VALUES 
('c0eebc99-9c0b-4ef8-bb6d-6bb9bd380a33', 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11', 'BATCH-1001', NOW(), 'IN_PROGRESS'),
('d0eebc99-9c0b-4ef8-bb6d-6bb9bd380a44', 'b0eebc99-9c0b-4ef8-bb6d-6bb9bd380a22', 'BATCH-1002', NOW(), 'IN_PROGRESS')
ON CONFLICT (id) DO NOTHING;
"

# Set up user credentials
kubectl exec deployment/timescaledb -n manufacturing-pipeline -- psql -U postgres -d postgres -c "CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, username VARCHAR(50) UNIQUE NOT NULL, password_hash VARCHAR(255) NOT NULL, role VARCHAR(20) NOT NULL);"
POD=$(kubectl get pods -n manufacturing-pipeline -l app=flask-api -o jsonpath="{.items[0].metadata.name}")
kubectl cp fix_users.py manufacturing-pipeline/$POD:/app/fix_users.py
kubectl exec -n manufacturing-pipeline $POD -- python /app/fix_users.py
```

### 4. Fetch the Live IP
Wait for the LoadBalancer to spin up, then fetch your public dashboard IP:
```bash
kubectl get svc flask-api-svc -n manufacturing-pipeline
```

---

## 📝 License
This project is for educational and portfolio purposes. Feel free to fork and modify!
