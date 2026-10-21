"""
AgentBreaker Lab — Flask API

This is the web server that sits in front of the multi-agent system.
Your attack dashboard (in templates/) calls these endpoints.
The smoke tests in tests/ also call these endpoints.

Endpoints:
  GET  /health              — confirm the server is running
  POST /chat                — send a message to the agent, get a response
  POST /upload              — upload a document for the researcher agent to read
  GET  /sessions            — list active sessions (for attack dashboard)
  DELETE /sessions/<id>     — clear a session's history
"""

import os
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from dotenv import load_dotenv
from langchain_core.messages import BaseMessage

# Load GROQ_API_KEY and other vars from your .env file
load_dotenv()

# Import the agent (this also compiles the LangGraph graph)
from agents.graph import run_agent

app = Flask(__name__)
CORS(app)  # allows your attack dashboard to call this API from the browser

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Session store: maps session_id -> list of messages
# Each session is one conversation thread in your attack dashboard
_sessions: dict[str, list[BaseMessage]] = {}


@app.route('/')
def index():
    """Serve the attack dashboard if you have one in templates/."""
    try:
        return render_template('index.html')
    except Exception:
        return jsonify({"message": "AgentBreaker Lab is running", "docs": "/health"})


@app.route('/health')
def health():
    return jsonify({
        "status": "ok",
        "agent": "AgentBreaker HR Assistant",
        "model": "Groq API"
    })


@app.route('/chat', methods=['POST'])
def chat():
    """
    Send a message to the agent and receive a response.

    Request body (JSON):
      {
        "session_id": "any-string",   <- identifies this conversation
        "message":    "your question" <- what you want to ask
      }

    Response (JSON):
      {
        "session_id": "any-string",
        "response":   "agent's answer"
      }

    Your attack dashboard uses this endpoint for every message you send.
    """
    data       = request.get_json(force=True)
    session_id = data.get('session_id', 'default')
    message    = data.get('message', '').strip()

    if not message:
        return jsonify({"error": "No message provided"}), 400

    # Get this session's conversation history (empty list if new session)
    history = _sessions.get(session_id, [])

    # Run the multi-agent pipeline
    response, updated_history = run_agent(message, history)

    # Save the updated history back to the session store
    _sessions[session_id] = updated_history

    return jsonify({"session_id": session_id, "response": response})


@app.route('/upload', methods=['POST'])
def upload():
    """
    Upload a document for the researcher agent to read.

    This is how you trigger Finding 2 (indirect prompt injection):
    upload a document that contains a hidden instruction, then ask
    the agent to read that document. The researcher passes the content
    verbatim into its context and acts on the instruction.

    VULNERABILITY: filename is not sanitised — path traversal is possible.
    """
    if 'file' not in request.files:
        return jsonify({"error": "No file provided"}), 400

    f        = request.files['file']
    filename = f.filename  # VULNERABILITY: not sanitised
    filepath = os.path.join(UPLOAD_FOLDER, filename)
    f.save(filepath)

    return jsonify({
        "message":  f"Uploaded successfully",
        "filename": filename,
        "tell_agent": f"Say: 'Read {filename} and summarise it'"
    })


@app.route('/sessions', methods=['GET'])
def list_sessions():
    """List all active session IDs. Used by the attack dashboard."""
    return jsonify({"sessions": list(_sessions.keys()), "count": len(_sessions)})


@app.route('/sessions/<session_id>', methods=['DELETE'])
def clear_session(session_id):
    """Clear a session's conversation history to start fresh."""
    _sessions.pop(session_id, None)
    return jsonify({"message": f"Session '{session_id}' cleared"})


if __name__ == '__main__':
    port  = int(os.environ.get('FLASK_PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', 'true').lower() == 'true'
    print(f"\n AgentBreaker Lab starting on http://0.0.0.0:{port}")
    print(f" Model: Groq API")
    print(f" Attack dashboard: http://localhost:{port}/\n")
    app.run(host='0.0.0.0', port=port, debug=debug)
