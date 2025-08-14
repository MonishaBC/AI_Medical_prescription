from flask import Flask, request, render_template
import os
from model import detect_prescription
import re

app = Flask(__name__)

UPLOAD_FOLDER = os.path.join('static', 'uploads')
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)


def generate_patient_report(raw_text):
    import re
    report = ""

    # Patient Info
    name_match = re.search(r"NAME\s*[:]*\s*([\w\s\.]+)", raw_text, re.IGNORECASE)
    age_match = re.search(r"AGE\s*/\s*SEX\s*(\d+)\s*/\s*([MF])", raw_text, re.IGNORECASE)
    doctor_match = re.search(r"REF BY\s*([A-Z\s\.\,]+)", raw_text, re.IGNORECASE)

    name = name_match.group(1).strip() if name_match else "Unknown"
    age = age_match.group(1) if age_match else "Unknown"
    sex = age_match.group(2) if age_match else "Unknown"
    doctor = doctor_match.group(1).strip() if doctor_match else "Unknown"

    report += f"Patient: {name}, Age: {age}, Sex: {sex}\n"
    report += f"Referred by: {doctor}\n\n"

    # Extract test lines (robust for messy formats)
    lines = raw_text.splitlines()
    report += "Test Results:\n"
    found = False
    for line in lines:
        # Look for lines that have a test name and numeric value
        match = re.search(r"\|\s*([\w\s]+)\s*\|\s*([\d\.]+)\s*ng[\/mi]*\s*\|?\s*([\w\s~\d\.\-]*)", line, re.IGNORECASE)
        if match:
            found = True
            test_name = match.group(1).strip()
            value = match.group(2).strip()
            ref = match.group(3).strip() if match.group(3) else "Reference not available"

            # Interpretation (if reference available)
            ref_nums = re.findall(r"[\d\.]+", ref)
            if len(ref_nums) >= 2:
                low_ref, high_ref = float(ref_nums[0]), float(ref_nums[1])
                val_float = float(value)
                if val_float < low_ref:
                    interpretation = "Below normal range."
                elif val_float > high_ref:
                    interpretation = "Above normal range."
                else:
                    interpretation = "Within normal range."
            else:
                interpretation = "Check with your doctor for details."

            report += f"- {test_name}: {value} ng/ml (Reference: {ref})\n"
            report += f"  Interpretation: {interpretation}\n"

    if not found:
        report += "No detailed test results found.\n"

    # Summary
    report += "\n==== SUMMARY ====\n"
    report += "Your test results have been analyzed.\n"
    report += "Please consult your doctor for further guidance if necessary.\n"

    return report


@app.route("/", methods=["GET", "POST"])
def index():
    detected_text = None
    formatted_report = None
    if request.method == "POST":
        if "file" not in request.files:
            detected_text = "No file part in the request."
        else:
            file = request.files["file"]
            if file.filename == "":
                detected_text = "No file selected."
            else:
                file_path = os.path.join(UPLOAD_FOLDER, file.filename)
                file.save(file_path)

                # Detect prescription text
                detected_text = detect_prescription(file_path)

                # Generate patient-friendly report
                formatted_report = generate_patient_report(detected_text)

    return render_template("index.html", detected_text=detected_text, formatted_report=formatted_report)

if __name__ == "__main__":
    app.run(debug=True)

