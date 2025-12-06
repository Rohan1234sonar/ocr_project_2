import os
import shutil
import json
import re
import cv2
import easyocr
import matplotlib.pyplot as plt

def process_images_in_folder(input_folder, output_json_folder, processed_img_folder):
    """
    Process all images in a folder for OCR, save results to JSON,
    move the processed images to another folder, and delete from the original folder.
    
    input_folder: str -> folder containing new images
    output_json_folder: str -> folder to save JSON files
    processed_img_folder: str -> folder to move processed images
    """
    # Ensure output folders exist
    os.makedirs(output_json_folder, exist_ok=True)
    os.makedirs(processed_img_folder, exist_ok=True)
    
    # Get all image files in input folder
    img_files = [f for f in os.listdir(input_folder) if f.lower().endswith(('.png', '.jpg', '.jpeg'))]
    if not img_files:
        print("No images found in the folder.")
        return
    
    reader = easyocr.Reader(['en'])
    
    for img_file in img_files:
        img_path = os.path.join(input_folder, img_file)
        print(f"Processing: {img_path}")
        
        # OCR
        result = reader.readtext(img_path)
        extracted = [text for (bbox, text, prob) in result if prob >= 0.2]
        
        # Find keywords or numbers
        keywords = ("VNI", "VHI", "VH1", "VN1")
        ocr_dict = next((text for text in extracted if text.strip().upper().startswith(keywords)), None)
        
        if ocr_dict:
            print(f"Keyword recognized: {ocr_dict}")
        else:
            numbers = []
            for text in extracted:
                match = re.findall(r'\d+', text)
                if match:
                    numbers.extend(match)
            if numbers:
                print(f"Remaining quantity of the fuel: {numbers}")
                ocr_dict = numbers
            else:
                print("Not recognized: neither sequence nor numbers found in image.")
                ocr_dict = None
        
        # Save JSON
        json_file_name = os.path.splitext(img_file)[0] + "_ocr.json"
        json_file_path = os.path.join(output_json_folder, json_file_name)
        with open(json_file_path, "w") as f:
            json.dump(ocr_dict, f, indent=4)
        print(f"Saved JSON: {json_file_path}")
        
        # Move image to processed folder
        dest_path = os.path.join(processed_img_folder, img_file)
        shutil.move(img_path, dest_path)
        print(f"Moved image to: {dest_path}")
        
    print("All images processed successfully.")


input_folder = r"C:\Ocr_Project\static\uploaded"
output_json_folder = r"C:\Ocr_Project\static\uploaded\master_ocr.json"
processed_img_folder = r"C:\Ocr_Project\processed_images"

process_images_in_folder(input_folder, output_json_folder, processed_img_folder)