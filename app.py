"""
NEXUS — Supply Chain Intelligence Platform
Main Application Entry Point
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template, send_from_directory
from flask_socketio import SocketIO, emit
from flask_cors import CORS
from config import config
from database.models import init_db
from agents.orchestrator import AgentOrchestrator
from api.routes import api
from api.maps import maps_api

# ── Application Factory ──────────────────────────────────────────────────────

app = Flask(__name__, static_folder="static", template_folder="templates")
app.config["SECRET_KEY"] = config.SECRET_KEY
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

# ── Initialize Database & Agents ─────────────────────────────────────────────

init_db()

# Auto-seed if database is empty
from database.models import Session, Shipment
_session = Session()
if _session.query(Shipment).count() == 0:
    _session.close()
    print("[NEXUS] Empty database detected — seeding mock data …")
    from database.seed_data import seed_all
    seed_all()
else:
    _session.close()

orchestrator = AgentOrchestrator()
app.config["ORCHESTRATOR"] = orchestrator

# Wire event bus → Socket.IO so notifications push to browser in real time
from services.event_bus import event_bus

def _push_notification_to_clients(event):
    data = event.get("data", {})
    socketio.emit("new_notification", data)

event_bus.subscribe("new_notification", _push_notification_to_clients)

# ── Register API Blueprint ───────────────────────────────────────────────────

app.register_blueprint(api)
app.register_blueprint(maps_api)


# ── Page Routes ──────────────────────────────────────────────────────────────

@app.route("/")
def dashboard():
    return render_template("dashboard.html")


@app.route("/driver")
def driver_view():
    return render_template("driver.html")


@app.route("/analytics")
def analytics_view():
    return render_template("analytics.html")


@app.route("/pitch")
def pitch_view():
    return render_template("pitch.html")


# ── WebSocket Events ─────────────────────────────────────────────────────────

@socketio.on("connect")
def on_connect():
    print("[WS] Client connected")
    emit("connected", {"status": "ok", "message": "Connected to NEXUS"})


@socketio.on("agent_query")
def on_agent_query(data):
    query = data.get("query", "")
    context = data.get("context", {})
    result = orchestrator.route_query(query, context)
    emit("agent_response", result)


@socketio.on("voice_command")
def on_voice_command(data):
    text = data.get("text", "")
    shipment_id = data.get("shipment_id")
    agent = orchestrator.get_agent("driver_voice")
    result = agent.process_text_command(text, shipment_id)
    emit("voice_response", result)


@socketio.on("request_fleet_update")
def on_fleet_update():
    agent = orchestrator.get_agent("dashboard")
    positions = agent.get_fleet_positions()
    emit("fleet_update", positions)


# ── Main ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    print(f"""
╔══════════════════════════════════════════════════════╗
║              N E X U S                               ║
║       Supply Chain Intelligence Platform             ║
║                                                      ║
║  Dashboard  → http://localhost:{port}                 ║
║  Driver App → http://localhost:{port}/driver           ║
║  Analytics  → http://localhost:{port}/analytics        ║
╚══════════════════════════════════════════════════════╝
    """)
    socketio.run(app, host="0.0.0.0", port=port, debug=config.DEBUG, allow_unsafe_werkzeug=True)
