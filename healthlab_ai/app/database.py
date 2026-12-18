
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "healthlab.db"

# Example adult reference intervals only. Actual ranges vary by lab, method, age and sex.
SEED = [
    ("WBC", "گلبول سفید", "10^3/µL", 4.0, 11.0, "CBC"),
    ("RBC", "گلبول قرمز", "10^6/µL", 4.2, 5.9, "CBC"),
    ("HGB", "هموگلوبین", "g/dL", 12.0, 17.5, "CBC"),
    ("HCT", "هماتوکریت", "%", 36.0, 52.0, "CBC"),
    ("PLT", "پلاکت", "10^3/µL", 150.0, 450.0, "CBC"),
    ("MCV", "حجم متوسط گلبول قرمز", "fL", 80.0, 100.0, "CBC"),
    ("MCH", "هموگلوبین متوسط هر گلبول", "pg", 27.0, 33.0, "CBC"),
    ("GLU", "قند خون ناشتا", "mg/dL", 70.0, 99.0, "Biochemistry"),
    ("CHOL", "کلسترول تام", "mg/dL", 0.0, 200.0, "Lipid"),
    ("HDL", "کلسترول HDL", "mg/dL", 40.0, 9999.0, "Lipid"),
    ("LDL", "کلسترول LDL", "mg/dL", 0.0, 100.0, "Lipid"),
    ("TG", "تری‌گلیسرید", "mg/dL", 0.0, 150.0, "Lipid"),
    ("CREAT", "کراتینین", "mg/dL", 0.6, 1.3, "Biochemistry"),
    ("ALT", "آنزیم کبدی ALT", "U/L", 7.0, 56.0, "Liver"),
    ("AST", "آنزیم کبدی AST", "U/L", 10.0, 40.0, "Liver"),
    ("TSH", "هورمون محرک تیروئید", "mIU/L", 0.4, 4.0, "Thyroid"),
]

def connect():
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS markers (
            code TEXT PRIMARY KEY, name TEXT NOT NULL, unit TEXT NOT NULL,
            low REAL NOT NULL, high REAL NOT NULL, category TEXT NOT NULL
        )""")
        con.execute("""CREATE TABLE IF NOT EXISTS analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            payload TEXT NOT NULL, summary TEXT NOT NULL
        )""")
        count = con.execute("SELECT COUNT(*) FROM markers").fetchone()[0]
        if count == 0:
            con.executemany("INSERT INTO markers VALUES (?,?,?,?,?,?)", SEED)
