import paho.mqtt.client as mqtt
import time
import json
import random
import os

# Configuration
BROKER = os.environ.get("MQTT_BROKER_HOST", "localhost")
PORT = 1883
TOPIC = "factory/machine/telemetry"
CLIENT_ID = "factory_edge_gateway_publisher"

def main():
    print(f"Starting {CLIENT_ID}...")
    
    # Initialize MQTT Client
    try:
        # For paho-mqtt >= 2.0.0
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, CLIENT_ID)
    except AttributeError:
        # For paho-mqtt < 2.0.0
        client = mqtt.Client(CLIENT_ID)

    try:
        print(f"Attempting to connect to {BROKER}:{PORT}...")
        client.connect(BROKER, PORT, 60)
    except Exception as e:
        print(f"Error connecting to MQTT broker: {e}")
        print(f"Ensure an MQTT broker is running on {BROKER}:{PORT}.")
        return

    # Start the network loop in a separate thread
    client.loop_start()

    machine_ids = ["machine-A", "machine-B"]
    try:
        # Publish simulated telemetry
        while True:
            is_outlier = random.random() < 0.15
            
            if is_outlier:
                # 50/50 chance between the two defect conditions
                if random.random() < 0.5:
                    temp = round(random.uniform(110.0, 125.0), 2)
                    vib = round(random.uniform(5.5, 7.0), 2)
                    curr = round(random.uniform(10.0, 15.0), 2)
                    flow = round(random.uniform(4.0, 7.0), 2)
                else:
                    temp = round(random.uniform(70.0, 90.0), 2)
                    vib = round(random.uniform(1.0, 3.0), 2)
                    curr = round(random.uniform(22.0, 26.0), 2)
                    flow = round(random.uniform(0.5, 1.5), 2)
            else:
                temp = round(random.uniform(70.0, 90.0), 2)
                vib = round(random.uniform(1.0, 3.0), 2)
                curr = round(random.uniform(10.0, 15.0), 2)
                flow = round(random.uniform(4.0, 7.0), 2)

            data = {
                "machine_id": random.choice(machine_ids),
                "temperature": temp,
                "spindle_speed": round(random.uniform(1400.0, 1600.0), 2),
                "vibration": vib,
                "pressure": round(random.uniform(25.0, 35.0), 2),
                "humidity": round(random.uniform(30.0, 60.0), 2),
                "motor_current": curr,
                "coolant_flow": flow,
                "time": time.time()
            }
            client.publish(TOPIC, json.dumps(data))
            print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] Published: {data}")
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nDisconnecting...")
        client.loop_stop()
        client.disconnect()
        print("Disconnected. Exiting.")

if __name__ == "__main__":
    main()
