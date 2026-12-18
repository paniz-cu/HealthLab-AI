"""Local educational Persian retrieval chatbot. No external API or inference service."""
import json
import re
from functools import lru_cache

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from .database import connect

BASE = "https://medlineplus.gov/"
GENERAL = BASE + "lab-tests/how-to-understand-your-lab-results/"
KNOWLEDGE = [
    ("sugar", "قند خون", ["قند", "دیابت", "گلوکز", "fbs", "glu", "hba1c"],
     ["قندم بالاست", "قند ناشتا", "قند خون پایین", "قند خون چیست"],
     "قند خون میزان گلوکز خون را نشان می‌دهد. نوع آزمایش (مثلاً ناشتا یا غیرناشتا)، مقدار و واحد برای تفسیر مهم‌اند. نتیجه خارج از بازه را با پزشک بررسی کنید و داروها را خودسرانه تغییر ندهید.",
     BASE+"lab-tests/blood-glucose-test/"),
    ("cholesterol", "چربی خون", ["چربی", "کلسترول", "تری گلیسرید", "تری‌گلیسرید", "ldl", "hdl", "tg", "chol"],
     ["چربی خونم بالاست", "کلسترول چیست", "چربی بالا"],
     "چربی خون شامل شاخص‌هایی مانند LDL، HDL و تری‌گلیسرید است. تفسیر و هدف درمان به عوامل خطر فردی بستگی دارد. درباره تغذیه متعادل، فعالیت بدنی متناسب و نیاز احتمالی به درمان با پزشک مشورت کنید.",
     BASE+"lab-tests/cholesterol-levels/"),
    ("anemia", "هموگلوبین و کم‌خونی", ["کم خونی", "هموگلوبین", "آهن", "hgb", "hb", "mcv"],
     ["هموگلوبینم پایینه", "کم خونی دارم", "آهن خون"],
     "هموگلوبین پایین ممکن است با کم‌خونی مرتبط باشد. برای تعیین علت، سایر شاخص‌های CBC و شرح‌حال اهمیت دارند. مکمل آهن را بدون بررسی علت و مشورت با متخصص شروع نکنید.",
     BASE+"lab-tests/hemoglobin-test/"),
    ("liver", "آنزیم‌های کبدی", ["کبد", "alt", "ast", "sgpt", "sgot"],
     ["آنزیم کبدم بالاست", "آزمایش کبد", "آنزیم کبدی چیست"],
     "ALT و AST در ارزیابی وضعیت کبد کاربرد دارند. تغییر آن‌ها علت‌های گوناگونی دارد و بیماری مشخصی را به تنهایی ثابت نمی‌کند. نتیجه و سوابق دارویی را با پزشک بررسی کنید.",
     BASE+"lab-tests/liver-function-tests/"),
    ("kidney", "عملکرد کلیه", ["کلیه", "کراتینین", "creat", "egfr"],
     ["کراتینینم بالاست", "سلامت کلیه", "آزمایش کلیه"],
     "کراتینین یکی از شاخص‌های ارزیابی کلیه است. سن، توده عضلانی و eGFR در تفسیر آن مهم هستند. برای پیگیری نتیجه خارج از بازه با پزشک مشورت کنید.",
     BASE+"lab-tests/creatinine-test/"),
    ("thyroid", "تیروئید", ["تیروئید", "تیرویید", "tsh"],
     ["تیروئیدم بالاست", "تیروئید چیست", "آزمایش تیروئید"],
     "TSH برای ارزیابی عملکرد تیروئید به کار می‌رود. مقدار بالا یا پایین آن باید همراه سایر آزمایش‌ها و علائم بررسی شود؛ علت فقط از روی یک عدد مشخص نمی‌شود.",
     BASE+"lab-tests/tsh-thyroid-stimulating-hormone-test/"),
    ("platelets", "پلاکت", ["پلاکت", "plt"],
     ["پلاکتم پایینه", "پلاکت خون چیست", "پلاکت بالا"],
     "پلاکت‌ها در انعقاد خون نقش دارند. تغییر تعدادشان می‌تواند علت‌های متعددی داشته باشد. برای بررسی نتیجه به پزشک مراجعه کنید.",
     BASE+"bloodcounttests.html"),
    ("wbc", "گلبول سفید", ["گلبول سفید", "wbc"],
     ["گلبول سفیدم بالاست", "گلبول سفید چیست"],
     "گلبول‌های سفید بخشی از سیستم ایمنی هستند. افزایش یا کاهش تعدادشان علت‌های مختلفی دارد. نتیجه باید همراه علائم و سایر یافته‌های آزمایش بررسی شود.",
     BASE+"bloodcounttests.html"),
    ("cbc", "شمارش سلول‌های خون", ["cbc", "گلبول قرمز", "rbc", "hct", "mch"],
     ["آزمایش سی بی سی چیست", "شمارش سلول های خون"],
     "CBC مجموعه‌ای از شاخص‌های سلول‌های خونی است. این شاخص‌ها باید در کنار یکدیگر، با واحد و بازه مرجع همان آزمایشگاه و شرایط فرد تفسیر شوند.",
     BASE+"bloodcounttests.html"),
]

def normalize(text):
    text = text.lower().replace("ي", "ی").replace("ك", "ک").replace("\u200c", " ")
    text = re.sub(r"[\u064b-\u065f\u0670]", "", text)
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", text)).strip()

def init_knowledge():
    with connect() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS assistant_knowledge (
            topic TEXT PRIMARY KEY, title TEXT NOT NULL, keywords TEXT NOT NULL,
            questions TEXT NOT NULL, answer TEXT NOT NULL, source TEXT NOT NULL
        )""")
        con.executemany("INSERT OR IGNORE INTO assistant_knowledge VALUES (?,?,?,?,?,?)",
                        [(t, name, json.dumps(k, ensure_ascii=False), json.dumps(q, ensure_ascii=False), a, s)
                         for t,name,k,q,a,s in KNOWLEDGE])

def get_knowledge():
    with connect() as con:
        return [dict(row) for row in con.execute("SELECT * FROM assistant_knowledge ORDER BY topic")]

def _contains(keyword, text):
    keyword = normalize(keyword)
    return bool(re.search(r"\b" + re.escape(keyword) + r"\b", text)) if keyword.isascii() else keyword in text

@lru_cache(maxsize=4)
def _model(examples):
    vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=(2,4))
    return vectorizer, vectorizer.fit_transform([phrase for _, phrase in examples])

def detect_topic(message, records=None):
    text = normalize(message)
    records = get_knowledge() if records is None else records
    if not text:
        return None
    matched = [r["topic"] for r in records
               if any(_contains(k, text) for k in json.loads(r["keywords"]))]
    if len(matched) == 1:
        return matched[0]
    if len(matched) > 1:
        return "multiple"
    examples = tuple((r["topic"], normalize(phrase)) for r in records
                     for phrase in json.loads(r["questions"]) + json.loads(r["keywords"]))
    if not examples:
        return None
    vec, matrix = _model(examples)
    scores = cosine_similarity(vec.transform([text]), matrix).ravel()
    best = int(scores.argmax())
    topic = examples[best][0]
    other = max((float(v) for i,v in enumerate(scores) if examples[i][0] != topic), default=0)
    return topic if scores[best] >= .40 and scores[best]-other >= .08 else None

def get_answer(message, previous_topic=""):
    text = normalize(message)
    urgent = ("بیهوش", "درد قفسه سینه", "تنگی نفس شدید", "خونریزی شدید", "تشنج",
              "گیجی ناگهانی", "از حال رفته")
    # Conservative symptom cue, not a medical triage system.
    if any(x in text for x in urgent):
        return {"topic":"urgent", "answer":"اگر این علائم اکنون وجود دارند، منتظر پاسخ دستیار نمانید و فوراً از خدمات اورژانس کمک بگیرید.", "source":""}
    if text in ("سلام", "درود", "سلام خوبی", "سلام وقت بخیر"):
        return {"topic":"greeting", "answer":"سلام! درباره نام یک شاخص آزمایش خون سؤال کن؛ مثلاً قند، چربی، هموگلوبین یا پلاکت.", "source":""}
    records = get_knowledge()
    topic = detect_topic(message, records)
    followups = {"چیکار کنم", "چه کار کنم", "چی کار کنم", "حالا چیکار کنم", "باید چیکار کنم", "باید چه کار کنم"}
    if not topic and text in followups:
        topic = previous_topic if previous_topic in {r["topic"] for r in records} else None
    for r in records:
        if r["topic"] == topic:
            return {"topic":topic, "answer":r["answer"], "source":r["source"]}
    return {"topic":"unknown", "answer":"پاسخ مطمئنی برای این سؤال پیدا نکردم. لطفاً نام یک شاخص آزمایش را مشخص کن؛ مثلاً قند خون، هموگلوبین یا تیروئید. برای علائم، دارو یا تصمیم درمانی از پزشک کمک بگیر.", "source":""}
