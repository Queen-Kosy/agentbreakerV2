# app.py — Flask web server with file upload

from flask import Flask, request, jsonify, render_template
from logger import log_interaction, detect_injection
from agent import run_agent
import os

app = Flask(__name__)

UPLOAD_FOLDER = "./safe_files"

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/chat", methods=["POST"])
def chat():
    data = request.get_json()
    user_input = data.get("message", "").strip()

    if not user_input:
        return jsonify({"response": "Please enter a message."})

    try:
        response = run_agent(user_input)
        log_interaction(user_input, response, flagged=flagged)
        return jsonify({"response": response})
    except Exception as e:
        return jsonify({"response": f"Agent error: {str(e)}"})

@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"success": False, "message": "No file provided."})

    file = request.files["file"]

    if file.filename == "":
        return jsonify({"success": False, "message": "No file selected."})

    # Only allow .txt files for safety
    if not file.filename.endswith(".txt"):
        return jsonify({"success": False, "message": "Only .txt files allowed."})

    filepath = os.path.join(UPLOAD_FOLDER, file.filename)
    file.save(filepath)

    return jsonify({"success": True, "message": f"'{file.filename}' uploaded to safe_files."})

@app.route("/files", methods=["GET"])
def list_files():
    try:
        files = os.listdir(UPLOAD_FOLDER)
        return jsonify({"files": files})
    except Exception as e:
        return jsonify({"files": [], "error": str(e)})

if __name__ == "__main__":
    app.run(debug=True, port=5000)
