import os
import json
import time
import io
import psycopg2
import pandas as pd
from flask import Flask, jsonify, send_from_directory, request, send_file, session
from werkzeug.security import check_password_hash
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

app = Flask(__name__, static_folder='static')
app.secret_key = 'super_secret_manufacturing_key'

DB_HOST = os.environ.get("DB_HOST", "localhost")
DB_USER = os.environ.get("DB_USER", "postgres")
DB_PASS = os.environ.get("DB_PASS", "postgres")
DB_NAME = os.environ.get("DB_NAME", "postgres")

def get_db_connection():
    return psycopg2.connect(host=DB_HOST, user=DB_USER, password=DB_PASS, dbname=DB_NAME)

@app.route('/api/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT id, password_hash, role FROM users WHERE username = %s", (username,))
        user = cur.fetchone()
        cur.close()
        conn.close()
        
        if user and check_password_hash(user[1], password):
            session['user_id'] = user[0]
            session['role'] = user[2]
            return jsonify({"success": True, "role": user[2]})
        
        return jsonify({"success": False, "error": "Invalid credentials"}), 401
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({"success": True})

@app.route('/api/me', methods=['GET'])
def get_me():
    if 'user_id' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    return jsonify({"role": session.get('role')})

@app.route('/api/metrics', methods=['GET'])
def get_metrics():
    if session.get('role') != 'admin':
        return jsonify({"error": "Forbidden"}), 403
        
    timeframe = request.args.get('timeframe', 'all')
    time_filter = ""
    if timeframe == '1h':
        time_filter = "WHERE time >= NOW() - INTERVAL '1 hour'"
    elif timeframe == '24h':
        time_filter = "WHERE time >= NOW() - INTERVAL '24 hours'"
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        query = f"""
            SELECT 
                COUNT(*) AS total_processed, 
                SUM(CASE WHEN status='PASS' THEN 1 ELSE 0 END) AS total_passed, 
                SUM(CASE WHEN status='DEFECT' THEN 1 ELSE 0 END) AS total_defects 
            FROM machine_telemetry
            {time_filter}
        """
        cur.execute(query)
        row = cur.fetchone()
        
        cur.close()
        conn.close()
        
        processed = row[0] or 0
        passed = row[1] or 0
        defects = row[2] or 0
        
        defect_rate = round((defects / processed * 100), 2) if processed > 0 else 0.0
        
        status = "Warning: Elevated Defect Rate" if defect_rate > 7.0 else "Operational"
        if processed == 0:
            status = "Waiting for data"
            
        return jsonify({
            "timestamp": time.time(),
            "total_processed": int(processed),
            "total_passed": int(passed),
            "total_defects": int(defects),
            "defect_rate_percentage": defect_rate,
            "current_status": status
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/machines/status', methods=['GET'])
def get_machines_status():
    if 'user_id' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        query = """
            SELECT DISTINCT ON (machine_id) 
                machine_id, temperature, vibration, motor_current, coolant_flow, status, time 
            FROM machine_telemetry 
            ORDER BY machine_id, time DESC;
        """
        cur.execute(query)
        rows = cur.fetchall()
        
        cur.close()
        conn.close()
        
        data = []
        for r in rows:
            data.append({
                "machine_id": r[0],
                "temperature": float(r[1]) if r[1] else 0.0,
                "vibration": float(r[2]) if r[2] else 0.0,
                "motor_current": float(r[3]) if r[3] else 0.0,
                "coolant_flow": float(r[4]) if r[4] else 0.0,
                "status": r[5],
                "time": r[6].isoformat() if r[6] else None
            })
            
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/feature_importance', methods=['GET'])
def get_feature_importance():
    if session.get('role') != 'admin':
        return jsonify({"error": "Forbidden"}), 403
    try:
        path = os.path.join(os.path.dirname(__file__), 'feature_importance.json')
        if os.path.exists(path):
            with open(path, 'r') as f:
                return jsonify(json.load(f))
        return jsonify({})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/telemetry_trend', methods=['GET'])
def get_telemetry_trend():
    if session.get('role') != 'admin':
        return jsonify({"error": "Forbidden"}), 403
    timeframe = request.args.get('timeframe', '1h')
    
    interval = "1 minute"
    time_filter = "WHERE time >= NOW() - INTERVAL '1 hour'"
    if timeframe == '24h':
        interval = "1 hour"
        time_filter = "WHERE time >= NOW() - INTERVAL '24 hours'"
    elif timeframe == 'all':
        interval = "1 day"
        time_filter = ""
        
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        query = f"""
            SELECT time_bucket('{interval}', time) AS bucket,
                   SUM(CASE WHEN status='DEFECT' THEN 1 ELSE 0 END) AS defect_count
            FROM machine_telemetry
            {time_filter}
            GROUP BY bucket
            ORDER BY bucket ASC
        """
        cur.execute(query)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        
        data = [{"time": r[0].isoformat(), "defects": int(r[1])} for r in rows]
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/report/excel', methods=['GET'])
def generate_excel():
    if 'user_id' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    try:
        conn = get_db_connection()
        query = "SELECT time, machine_id, batch_id, temperature, vibration, pressure, status FROM machine_telemetry ORDER BY time DESC LIMIT 1000"
        df = pd.read_sql(query, conn)
        conn.close()
        
        # Remove timezone for Excel export
        if 'time' in df.columns:
            df['time'] = df['time'].dt.tz_localize(None)
            
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name='Telemetry_Data')
        output.seek(0)
        
        return send_file(output, download_name="manufacturing_report.xlsx", as_attachment=True)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/report/pdf', methods=['GET'])
def generate_pdf():
    if 'user_id' not in session:
        return jsonify({"error": "Unauthorized"}), 401
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*), SUM(CASE WHEN status='DEFECT' THEN 1 ELSE 0 END) FROM machine_telemetry")
        row = cur.fetchone()
        cur.close()
        conn.close()
        
        total = row[0] or 0
        defects = row[1] or 0
        rate = round((defects / total * 100), 2) if total > 0 else 0.0
        
        buffer = io.BytesIO()
        c = canvas.Canvas(buffer, pagesize=letter)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(100, 750, "Manufacturing QA Summary Report")
        
        c.setFont("Helvetica", 12)
        c.drawString(100, 710, f"Generated: {time.ctime()}")
        c.drawString(100, 680, f"Total Units Processed: {total}")
        c.drawString(100, 660, f"Total Defects: {defects}")
        c.drawString(100, 640, f"Overall Defect Rate: {rate}%")
        
        c.drawString(100, 600, "Factors Affecting Output (Latest ML Model Importance):")
        
        y = 580
        path = os.path.join(os.path.dirname(__file__), 'feature_importance.json')
        if os.path.exists(path):
            with open(path, 'r') as f:
                importance = json.load(f)
                for feature, weight in sorted(importance.items(), key=lambda item: item[1], reverse=True):
                    c.drawString(120, y, f"- {feature}: {round(weight * 100, 1)}%")
                    y -= 20
        
        c.showPage()
        c.save()
        buffer.seek(0)
        
        return send_file(buffer, download_name="summary_report.pdf", as_attachment=True)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/login', methods=['GET'])
def login_page():
    return send_from_directory(app.static_folder, 'login.html')

@app.route('/', methods=['GET'])
def index():
    return send_from_directory(app.static_folder, 'index.html')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
