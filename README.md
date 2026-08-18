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

## 📝 License
This project is for educational and portfolio purposes. Feel free to fork and modify!
