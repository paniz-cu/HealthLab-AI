
from .database import connect
import math

TIPS = {
    "WBC": "تغییر WBC می‌تواند با عفونت، التهاب، داروها یا عوامل دیگر مرتبط باشد؛ علت فقط با شرح‌حال و سایر یافته‌ها مشخص می‌شود.",
    "RBC": "تعداد گلبول قرمز باید همراه هموگلوبین، هماتوکریت و شرایط فرد تفسیر شود.",
    "HGB": "هموگلوبین پایین ممکن است با کم‌خونی مرتبط باشد؛ بررسی علت به شاخص‌های CBC و ارزیابی پزشک نیاز دارد.",
    "HCT": "هماتوکریت تحت تأثیر وضعیت آب بدن و عوامل خونی قرار می‌گیرد.",
    "PLT": "تغییر پلاکت می‌تواند علت‌های متعددی داشته باشد؛ در صورت کبودی یا خونریزی غیرعادی پیگیری پزشکی مهم است.",
    "MCV": "MCV به دسته‌بندی الگوی کم‌خونی کمک می‌کند و به‌تنهایی علت را مشخص نمی‌کند.",
    "MCH": "MCH در کنار MCV و هموگلوبین برای بررسی الگوی گلبول‌های قرمز کاربرد دارد.",
    "GLU": "تفسیر قند به ناشتا بودن، زمان نمونه‌گیری، داروها و گاهی آزمایش تکمیلی مانند HbA1c وابسته است.",
    "CHOL": "ارزیابی کلسترول باید همراه سایر چربی‌ها و ریسک‌فاکتورهای قلبی‌عروقی انجام شود.",
    "HDL": "HDL یکی از اجزای پروفایل چربی است؛ تفسیر آن به‌تنهایی برای تعیین ریسک کافی نیست.",
    "LDL": "هدف LDL بر اساس ریسک قلبی‌عروقی فرد تعیین می‌شود و ممکن است با بازه عمومی تفاوت داشته باشد.",
    "TG": "تری‌گلیسرید می‌تواند از غذا، الکل، قند خون و عوامل دیگر تأثیر بگیرد.",
    "CREAT": "کراتینین باید با سن، توده عضلانی و eGFR تفسیر شود؛ یک عدد به‌تنهایی عملکرد کلیه را تعیین نمی‌کند.",
    "ALT": "ALT ممکن است تحت تأثیر کبد چرب، داروها، الکل و علل دیگر باشد؛ نتیجه نیازمند ارزیابی بالینی است.",
    "AST": "AST اختصاصی کبد نیست و می‌تواند از عضله نیز تأثیر بگیرد.",
    "TSH": "TSH معمولاً همراه علائم و در صورت نیاز FT4 تفسیر می‌شود."
}

def analyze(values):
    results = []
    with connect() as con:
        markers = {r["code"]: dict(r) for r in con.execute("SELECT * FROM markers")}
    for item in values:
        code = item["code"].upper()
        if code not in markers:
            continue
        m = markers[code]
        value = float(item["value"])
        low = float(item.get("low", m["low"]))
        high = float(item.get("high", m["high"]))
        if not all(math.isfinite(x) for x in (value, low, high)) or value < 0 or low < 0 or low >= high:
            raise ValueError("Invalid value or reference interval")
        unit = item.get("unit") or m["unit"]
        if unit != m["unit"]:
            raise ValueError("Unsupported unit")
        source = "lab" if "low" in item and "high" in item else "demo"
        # A supplied laboratory range takes precedence over the generic demo interval.
        if value < low:
            status, label = "low", "پایین‌تر از بازه واردشده"
        elif value > high:
            status, label = "high", "بالاتر از بازه واردشده"
        else:
            status, label = "normal", "در محدوده بازه واردشده"
        results.append({
            "code": code, "name": m["name"], "value": value,
            "unit": unit, "low": low, "high": high, "range_source": source,
            "status": status, "label": label, "tip": TIPS.get(code, "")
        })
    return results
