from pyflink.datastream import StreamExecutionEnvironment
from pyflink.datastream.functions import SourceFunction, MapFunction
import time
import json
import random

# For prototyping without an actual MQTT broker running, we simulate the source.
class MqttSimulatedSource(SourceFunction):
    def __init__(self):
        self.running = True

    def run(self, ctx):
        machine_ids = ["machine-A", "machine-B"]
        while self.running:
            data = {
                "machine_id": random.choice(machine_ids),
                "temperature": round(random.uniform(70.0, 95.0), 2),
                "spindle_speed": round(random.uniform(1400.0, 1600.0), 2),
                "vibration": round(random.uniform(1.0, 4.0), 2),
                "time": time.time()
            }
            ctx.collect(json.dumps(data))
            time.sleep(1)

    def cancel(self):
        self.running = False


# Simulate a stateful enrichment function that polls a Postgres DB
class PostgresBatchEnricher(MapFunction):
    def __init__(self):
        # In a real app, you would set up your JDBC connection here.
        self.active_batches = {}

    def open(self, runtime_context):
        # Initialize mock "active" batches from our Postgres DB
        self.active_batches = {
            "machine-A": {"batch_id": "BATCH-1001", "start_time": time.time() - 3600},
            "machine-B": {"batch_id": "BATCH-2005", "start_time": time.time() - 1800}
        }
        
    def map(self, value):
        telemetry = json.loads(value)
        m_id = telemetry.get("machine_id")
        
        # In a real scenario, we might poll Postgres here if the batch is unknown,
        # or rely on a CoProcessFunction where the second stream is batch updates.
        
        active_batch = self.active_batches.get(m_id)
        if active_batch and telemetry["time"] >= active_batch["start_time"]:
            telemetry["batch_id"] = active_batch["batch_id"]
        else:
            telemetry["batch_id"] = "NO_ACTIVE_BATCH"
            
        return json.dumps(telemetry)
