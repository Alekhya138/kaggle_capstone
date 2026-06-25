"""
Tiffin Mitra - Flask UI Backend
Serves the single-page UI and exposes an API endpoint that routes
requests through the Orchestrator Agent.
"""

import os
import sys
import uuid
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from dotenv import load_dotenv
load_dotenv(Path(__file__).parent.parent / ".env")

from flask import Flask, render_template, request, jsonify, session
from agents import orchestrator, llm_client

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "tiffin-mitra-dev-secret-change-in-prod")

NO_INPUT_ACTIONS = ("insight", "offer")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/status")
def status():
    """Lets the UI show whether the LLM layer is active or running in
    rule-based fallback mode -- transparency about which mode is live."""
    return jsonify({"llm_available": llm_client.is_available()})


@app.route("/api/handle", methods=["POST"])
def handle():
    if "session_id" not in session:
        session["session_id"] = str(uuid.uuid4())
    session_id = session["session_id"]

    data = request.get_json(force=True) or {}
    user_input = data.get("message", "")
    action = data.get("action")  # 'ask' / 'content' / 'insight' / 'offer'

    if not user_input.strip() and action not in NO_INPUT_ACTIONS:
        return jsonify({"error": "Please type something first."}), 400

    result = orchestrator.handle_request(user_input, action_hint=action, session_id=session_id)
    return jsonify(result)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
