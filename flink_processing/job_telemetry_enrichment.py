import os
import json
import time
import pandas as pd
import paho.mqtt.client as mqtt
import psycopg2
import joblib

# Configuration
MQTT_BROKER = os.environ.get("MQTT_BROKER_HOST", "localhost")
MQTT_TOPIC = "factory/machine/telemetry"
DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_USER = os.environ.get("DB_USER", "postgres")
DB_PASS = os.environ.get("DB_PASS", "postgres")
DB_NAME = os.environ.get("DB_NAME", "postgres")

# Machine Mapping
MACHINE_IDS = {
    "machine-A": "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11",
    "machine-B": "b0eebc99-9c0b-4ef8-bb6d-6bb9bd380a22"
}
BATCH_IDS = {
    "machine-A": "c0eebc99-9c0b-4ef8-bb6d-6bb9bd380a33",
    "machine-B": "d0eebc99-9c0b-4ef8-bb6d-6bb9bd380a44"
}

print("Loading ML Model...")
model_path = os.path.join(os.path.dirname(__file__), '../ml_model/random_forest_model.pkl')
if not os.path.exists(model_path):
    # Fallback for docker deployment if model is copied locally
    model_path = os.path.join(os.path.dirname(__file__), 'random_forest_model.pkl')
model = joblib.load(model_path)

def get_db_connection():
    return psycopg2.connect(host=DB_HOST, user=DB_USER, password=DB_PASS, dbname=DB_NAME)

def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print(f"Connected to MQTT Broker at {MQTT_BROKER}")
        client.subscribe(MQTT_TOPIC)
    else:
        print(f"Failed to connect, return code {rc}")

def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode())
        m_name = data.get("machine_id")
        
        machine_uuid = MACHINE_IDS.get(m_name)
        batch_uuid = BATCH_IDS.get(m_name)
        
        if not machine_uuid:
            return

        # Extract all features
        features = [
            data.get('temperature', 80.0),
            data.get('spindle_speed', 1500.0),
            data.get('vibration', 2.0),
            data.get('pressure', 30.0),
            data.get('humidity', 45.0),
            data.get('motor_current', 12.0),
            data.get('coolant_flow', 5.0)
        ]
        
        df = pd.DataFrame([features], columns=[
            'temperature', 'spindle_speed', 'vibration', 
            'pressure', 'humidity', 'motor_current', 'coolant_flow'
        ])
        prediction = model.predict(df)[0]
        confidence = model.predict_proba(df)[0][1]
        status = "DEFECT" if prediction == 1 else "PASS"
        timestamp = data.get('time', time.time())
        
        print(f"[{m_name}] {status}. Telemetry: Temp={features[0]}, Vib={features[2]}, Press={features[3]}, Curr={features[5]}")

        # Database operations
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Insert telemetry
        cur.execute(
            "INSERT INTO machine_telemetry (time, machine_id, batch_id, temperature, spindle_speed, vibration, pressure, humidity, motor_current, coolant_flow, status) VALUES (to_timestamp(%s), %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)",
            (timestamp, machine_uuid, batch_uuid, features[0], features[1], features[2], features[3], features[4], features[5], features[6], status)
        )
        
        # Update batches and insert defect
        if prediction == 1:
            defect_reason = "Outlier telemetry"
            if df['temperature'].iloc[0] > 90 and df['vibration'].iloc[0] > 3.0:
                defect_reason = "High temp & vibration"
            elif df['motor_current'].iloc[0] > 15.0 and df['coolant_flow'].iloc[0] < 4.0:
                defect_reason = "High current & low flow"
            
            # Table schema: batch_id, detected_at, defect_type, severity, notes
            cur.execute(
                "INSERT INTO defect_records (batch_id, detected_at, defect_type, severity, notes) VALUES (%s, to_timestamp(%s), %s, %s, %s)",
                (
                    batch_uuid,
                    timestamp,
                    defect_reason,
                    "HIGH",
                    f"Confidence score: {confidence:.2f}"
                )
            )
            cur.execute(
                "UPDATE production_batches SET total_processed = total_processed + 1, total_defects = total_defects + 1 WHERE id = %s",
                (batch_uuid,)
            )
        else:
            cur.execute(
                "UPDATE production_batches SET total_processed = total_processed + 1, total_passed = total_passed + 1 WHERE id = %s",
                (batch_uuid,)
            )
            
        conn.commit()
        cur.close()
        conn.close()
        
    except Exception as e:
        print(f"Error processing message: {e}")

def main():
    print("Starting Streaming Processor...")
    try:
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, "streaming_processor")
    except AttributeError:
        client = mqtt.Client("streaming_processor")
        
    client.on_connect = on_connect
    client.on_message = on_message

    connected = False
    while not connected:
        try:
            client.connect(MQTT_BROKER, 1883, 60)
            connected = True
        except Exception as e:
            print(f"Retrying MQTT connection to {MQTT_BROKER}...")
            time.sleep(5)

    client.loop_forever()

if __name__ == '__main__':
    main()
