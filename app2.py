#app2.py

from flask import Flask, request, jsonify
import os
import json
from datetime import datetime
import requests   # ADDED FOR INTERNAL API CALL

app = Flask(__name__)

# Folder to store files
UPLOAD_FOLDER = r"C:\Ocr_Project\static\uploaded"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# JSON storage file
JSON_FILE = os.path.join(UPLOAD_FOLDER, "master_ocr.json")

# OCR SERVICE URL (app.py endpoint)
OCR_TRIGGER_URL = "http://127.0.0.1:5001/ocr-run"   # <-- CHANGE PORT IF DIFFERENT


@app.route("/")
def home():
    return jsonify({
        "message": "OCR API Running",
        "usage": "Send POST request to /upload with image + JSON payload"
    })


@app.route("/upload", methods=["POST"])
def upload_data():

    # Validate presence of image file
    if "image" not in request.files:
        return jsonify({"status": "failed", "message": "No image uploaded"}), 400
    
    image = request.files["image"]

    # Retrieve JSON payload (must be inside a field named 'payload')
    payload_raw = request.form.get("payload")

    try:
        payload = json.loads(payload_raw) if payload_raw else {}
    except json.JSONDecodeError:
        return jsonify({"status": "failed", "message": "Invalid JSON format in payload"}), 400

    # Create a unique file name if needed
    file_path = os.path.join(UPLOAD_FOLDER, image.filename)
    image.save(file_path)

    # Record structure
    new_entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "image_filename": image.filename,
        "payload": payload
    }

    # Read existing data
    if os.path.exists(JSON_FILE):
        try:
            with open(JSON_FILE, "r") as file:
                data = json.load(file)
                if not isinstance(data, list):
                    data = [data]
        except Exception:
            data = []
    else:
        data = []

    # Append new data
    data.append(new_entry)

    # Save updated JSON file
    with open(JSON_FILE, "w") as file:
        json.dump(data, file, indent=4)

    # ------------------------------------------
    # AUTO TRIGGER OCR SERVER AFTER FILE STORAGE
    # ------------------------------------------

    try:
        ocr_response = requests.post(OCR_TRIGGER_URL)
        ocr_result = ocr_response.json()

    except Exception as e:
        # OCR Server not running or unreachable
        return jsonify({
            "status": "success",
            "message": "Upload stored, but OCR not triggered automatically",
            "reason": str(e),
            "stored_image": image.filename,
            "stored_payload": payload
        })

    return jsonify({
        "status": "success",
        "message": "Image + Payload stored and OCR triggered",
        "stored_image": image.filename,
        "stored_payload": payload,
        "ocr_service_response": ocr_result
    })


@app.route("/data", methods=["GET"])
def retrieve_data():

    if not os.path.exists(JSON_FILE):
        return jsonify({"status": "error", "message": "No stored OCR records"}), 404
    
    with open(JSON_FILE, "r") as file:
        data = json.load(file)

    return jsonify({
        "status": "success",
        "total_records": len(data),
        "records": data
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
