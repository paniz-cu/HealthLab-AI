"""Conservative extraction of candidate values. All candidates need human review."""
import re

ALIASES = {
    "WBC": ("WBC", "White Blood Cell Count", "White Blood Cells"),
    "RBC": ("RBC", "Red Blood Cell Count", "Red Blood Cells"),
    "HGB": ("HGB", "Hb", "Hemoglobin", "Haemoglobin"),
    "HCT": ("HCT", "Hematocrit", "Haematocrit"),
    "PLT": ("PLT", "Platelet Count", "Platelets", "Platelet"),
    "MCV": ("MCV",), "MCH": ("MCH",),
    "GLU": ("FBS", "F.B.S", "Fasting Blood Sugar", "Blood Sugar Fasting", "Fasting Glucose", "Glucose (Fasting)", "Glucose", "GLU"),
    "CHOL": ("Total Cholesterol", "Cholesterol", "CHOL", "TC"),
    "HDL": ("HDL Cholesterol", "HDL-C", "HDL"),
    "LDL": ("LDL Cholesterol", "LDL-C", "LDL"),
    "TG": ("Triglycerides", "Triglyceride", "TG"),
    "CREAT": ("Creatinine", "CREAT", "Cr"),
    "ALT": ("ALT", "SGPT", "GPT"), "AST": ("AST", "SGOT", "GOT"),
    "TSH": ("TSH",),
}
# Longer names first to avoid interpreting HDL Cholesterol as total cholesterol.
LOOKUP = {alias.lower(): code for code, aliases in ALIASES.items() for alias in aliases}
LABEL = re.compile(r"^\s*(" + "|".join(re.escape(a) for a in sorted(LOOKUP, key=len, reverse=True)) + r")(?![\w-])", re.I)
NUM = r"(?:\d+(?:[.,]\d+)?|[.,]\d+)"
VALUE = re.compile(r"^\s*(?:[:=|]\s*)?(?:[HL*]\s+)?(" + NUM + r")(?![\d.,])", re.I)
RANGE = re.compile(r"(?<![\w.,^])(" + NUM + r")\s*(?:-|–|—|\bto\b)\s*(" + NUM + r")(?![\d.,])", re.I)
DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٫", "01234567890123456789.")

def number(s):
    return float(s.replace(",", "."))

def extract_candidates(text):
    found = []
    for line in text.translate(DIGITS).splitlines():
        # OCR table rows generally begin with a test name and then the measured value.
        match = LABEL.match(line)
        if not match:
            continue
        tail = line[match.end():]
        value_match = VALUE.match(tail)
        if not value_match:
            continue
        remainder = tail[value_match.end():]
        # A range alone or an inequality is not a measured value.
        if re.match(r"\s*(?:[-–—]|to\b)\s*" + NUM, remainder, re.I):
            continue
        # Reject ambiguous thousands separators and negative/non-numeric values.
        raw = value_match.group(1)
        if "," in raw and len(raw.split(",")[-1]) == 3:
            continue
        candidate = {"code": LOOKUP[match.group(1).lower()], "value": number(raw), "line": line.strip()}
        ranges = list(RANGE.finditer(remainder))
        if len(ranges) == 1:
            low, high = map(number, ranges[0].groups())
            if low < high:
                candidate.update(low=low, high=high)
        found.append(candidate)
    return found
