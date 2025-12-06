#app.py
from flask import Flask, jsonify, request
import json
import requests
import os
import shutil
import re
import easyocr

app = Flask(__name__)

# Paths
BASE_DIR = r"C:\Ocr_Project"
UPLOAD_FOLDER = os.path.join(BASE_DIR, "static", "uploaded")
PROCESSED_FOLDER = os.path.join(BASE_DIR, "static", "processed_images")
JSON_FILE_PATH = os.path.join(BASE_DIR, "master_ocr.json")

EXTERNAL_API_URL = ""


def clean_folder(folder):
    for f in os.listdir(folder):
        file_path = os.path.join(folder, f)
        if os.path.isfile(file_path):
            os.remove(file_path)


def process_images():
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)
    os.makedirs(PROCESSED_FOLDER, exist_ok=True)

    images = [f for f in os.listdir(UPLOAD_FOLDER) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]

    if not images:
        print("No images to process.")
        return {}

    reader = easyocr.Reader(['en'])
    ocr_results = {}

    print("Starting OCR Processing...")

    for image_name in images:
        img_path = os.path.join(UPLOAD_FOLDER, image_name)
        print(f"Processing image: {img_path}")

        result = reader.readtext(img_path)

        extracted_texts = [text for (_, text, prob) in result if prob >= 0.25]

        patterns = ("VNI", "VHI", "VH1", "VN1")
        ocr_value = next((text for text in extracted_texts if text.strip().upper().startswith(patterns)), None)

        if not ocr_value:
            numbers = []
            for text in extracted_texts:
                found = re.findall(r'\d+', text)
                if found:
                    numbers.extend(found)
            ocr_value = numbers if numbers else None

        ocr_results[image_name] = ocr_value

        shutil.move(img_path, os.path.join(PROCESSED_FOLDER, image_name))

    with open(JSON_FILE_PATH, "w") as json_file:
        json.dump(ocr_results, json_file, indent=4)

    print("OCR Completed.")

    clean_folder(UPLOAD_FOLDER)
    print("Upload folder cleaned. Ready for next cycle.")

    return ocr_results


@app.route("/")
def home():
    return jsonify({"message": "OCR Flask API is running"})


@app.route("/data", methods=["GET"])
def get_stored_data():
    if not os.path.exists(JSON_FILE_PATH):
        return jsonify({"error": "No OCR data found"}), 404
    
    with open(JSON_FILE_PATH, "r") as file:
        data = json.load(file)

    return jsonify(data)


@app.route("/data", methods=["POST"])
def run_and_send_data():
    ocr_output = process_images()

    if not ocr_output:
        return jsonify({"warning": "No new images found to process."})

    try:
        response = requests.post(EXTERNAL_API_URL, json=ocr_output)
        
        if response.status_code == 200:
            return jsonify({
                "message": "OCR completed and data sent successfully.",
                "ocr_data": ocr_output,
                "external_api_response": response.json()
            })

        return jsonify({
            "message": "OCR done, but sending data failed.",
            "status_code": response.status_code,
            "response": response.text
        }), response.status_code

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/ocr-run", methods=["POST"])
def trigger_from_app2():
    """Endpoint for app2.py to trigger OCR automatically."""
    result = process_images()
    return jsonify({
        "status": "OCR executed",
        "processed_images_count": len(result),
        "ocr_data": result
    })


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5001)
