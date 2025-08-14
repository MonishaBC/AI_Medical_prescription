import pytesseract
from PIL import Image
import re
from difflib import get_close_matches

# Tesseract path
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

# Reference ranges
reference_ranges = {
    "Hemoglobin": {"male": (13.5, 17.5), "female": (12.0, 15.5)},
    "WBC": {"any": (4000, 11000)},
    "Platelets": {"any": (150000, 450000)},
    "Vitamin D": {"any": (30, 100)},
    "Testosterone": {"male": (300, 1000), "female": (15, 70)},
    "TSH": {"any": (0.4, 4.0)},
}

recommendations = {
    "low": {
        "Hemoglobin": "Possible anemia. Consult doctor.",
        "WBC": "Low WBC count. Consult doctor.",
        "Platelets": "Low platelets. Consult doctor.",
        "Vitamin D": "Vitamin D deficiency. Consider supplements.",
        "Testosterone": "Low testosterone. Consult endocrinologist.",
        "TSH": "Possible hypothyroidism. Consult doctor."
    },
    "high": {
        "Hemoglobin": "High hemoglobin. Consult doctor.",
        "WBC": "High WBC count. Consult doctor.",
        "Platelets": "High platelets. Consult doctor.",
        "Vitamin D": "Excess vitamin D. Consult doctor.",
        "Testosterone": "High testosterone. Consult endocrinologist.",
        "TSH": "Possible hyperthyroidism. Consult doctor."
    }
}

def detect_prescription(image_path):
    """Read image and extract text using OCR"""
    try:
        img = Image.open(image_path)
        raw_text = pytesseract.image_to_string(img)
        # Clean text
        text = re.sub(r'[^\x00-\x7F]+', ' ', raw_text)
        text = re.sub(r'\n+', '\n', text).strip()
        return text
    except Exception as e:
        return f"Error processing image: {str(e)}"

def extract_tests(text):
    """Extract test names and numeric results using regex + fuzzy matching"""
    tests = {}
    if not text:
        return tests  # return empty dict instead of None
    lines = text.split("\n")
    for line in lines:
        line = line.strip()
        if not line:
            continue
        line = line.replace("O", "0").replace("l", "1")
        numbers = re.findall(r'\d+\.\d+|\d+', line)
        if not numbers:
            continue
        value = float(numbers[0])
        test_raw = re.split(r'\d', line)[0].strip()
        match = get_close_matches(test_raw, reference_ranges.keys(), n=1, cutoff=0.4)
        if match:
            test_name = match[0]
        else:
            test_name = test_raw
        tests[test_name] = value
    return tests


def analyze_tests(tests, patient_info):
    sex = patient_info.get("sex", "any").lower()
    report = f"\n--- Lab Report Analysis for {patient_info.get('name','Unknown')} ---\n\n"
    
    if not tests:
        return "No test results detected. Try a clearer image."
    
    for test, value in tests.items():
        ref = reference_ranges.get(test)
        if not ref:
            report += f"{test}: {value} --> Reference range not found.\n\n"
            continue
        low, high = ref.get(sex, ref.get("any"))
        if value < low:
            status = "Low"
            advice = recommendations["low"].get(test, "Consult doctor.")
        elif value > high:
            status = "High"
            advice = recommendations["high"].get(test, "Consult doctor.")
        else:
            status = "Normal"
            advice = "No immediate action required."
        report += f"{test}: {value} ({status})\nRecommendation: {advice}\n\n"
    return report
