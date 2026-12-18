
import io, os, shutil, subprocess, threading, time
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from PIL import Image, ImageOps, ImageEnhance
from .database import init_db, connect
from .analyzer import analyze
from .ocr_parser import extract_candidates
from .assistant import init_knowledge, get_answer

app = FastAPI(title="HealthLab AI", description="Educational blood test helper")
STATIC = Path(__file__).resolve().parent / "static"
OCR_LOCK = threading.BoundedSemaphore(1)

@app.middleware("http")
async def demo_limits(request, call_next):
    if request.url.path.startswith("/api/") and request.method == "POST":
        limit = 9 * 1024 * 1024 if request.url.path == "/api/ocr" else 65536
        try:
            if int(request.headers.get("content-length", "0")) > limit:
                return JSONResponse({"detail":"حجم درخواست بیش از حد مجاز است."}, status_code=413)
        except ValueError:
            return JSONResponse({"detail":"درخواست معتبر نیست."}, status_code=400)
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response

@app.get("/healthz")
def healthz():
    return {"ok": True}

@app.get("/demo-report")
def demo_report():
    return FileResponse(STATIC.parent.parent / "samples" / "demo_lab_report.png", filename="demo_lab_report.png")
app.mount("/static", StaticFiles(directory=STATIC), name="static")

@app.on_event("startup")
def startup():
    init_db()
    init_knowledge()

@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")

@app.get("/api/markers")
def markers():
    with connect() as con:
        return [dict(r) for r in con.execute("SELECT * FROM markers ORDER BY category, name")]

class AnalysisRequest(BaseModel):
    values: list[dict] = Field(min_length=1, max_length=32)

@app.post("/api/analyze")
def do_analyze(req: AnalysisRequest):
    try:
        results = analyze(req.values)
    except (ValueError, TypeError, KeyError):
        raise HTTPException(400, "اطلاعات واردشده معتبر نیست.")
    if not results:
        raise HTTPException(400, "هیچ شاخص شناخته‌شده‌ای برای تحلیل ارسال نشده است.")
    abnormal = sum(1 for r in results if r["status"] != "normal")
    summary = f"{len(results)} شاخص بررسی شد؛ {abnormal} مورد خارج از بازه واردشده است."
    # Demo: do not persist submitted test values or chat messages.
    return {"summary": summary, "results": results,
            "notice": "این خروجی صرفاً آموزشی است و تشخیص پزشکی یا توصیه درمانی محسوب نمی‌شود."}

@app.post("/api/ocr")
def ocr(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(400, "لطفاً یک فایل تصویری ارسال کنید.")

    # Keep request and decoded-image memory bounded on small Render instances.
    data = file.file.read(8 * 1024 * 1024 + 1)
    if len(data) > 8 * 1024 * 1024:
        raise HTTPException(413, "حجم تصویر باید کمتر از ۸ مگابایت باشد.")

    if not OCR_LOCK.acquire(blocking=False):
        raise HTTPException(429, "خواندن تصویر دیگری در حال انجام است. کمی بعد تلاش کنید.")

    started = time.perf_counter()
    try:
        with Image.open(io.BytesIO(data)) as source:
            if getattr(source, "n_frames", 1) > 1:
                source.seek(0)
            if source.width * source.height > 16_000_000:
                raise HTTPException(400, "ابعاد تصویر بیش از حد مجاز است. لطفاً تصویر را کوچک‌تر کنید.")

            # Resize before RGB/grayscale conversion to avoid several full-size
            # copies of high-resolution phone photos in RAM.
            image = ImageOps.exif_transpose(source)
            image.thumbnail((2000, 2000), Image.Resampling.LANCZOS)
            img = image.convert("L")
            img = ImageEnhance.Contrast(img).enhance(1.5)

            exe = os.getenv("TESSERACT_CMD") or shutil.which("tesseract")
            if not exe:
                raise FileNotFoundError("Tesseract")

            png = io.BytesIO()
            img.save(png, format="PNG", compress_level=1)
            lang = os.getenv("OCR_LANG", "eng")
            result = subprocess.run(
                [exe, "stdin", "stdout", "-l", lang, "--oem", "1", "--psm", "6"],
                input=png.getvalue(), capture_output=True,
                timeout=int(os.getenv("OCR_TIMEOUT_SECONDS", "45")), check=True
            )
            text = result.stdout.decode("utf-8", errors="replace")
            found = extract_candidates(text)
            elapsed_ms = (time.perf_counter() - started) * 1000
            return JSONResponse(
                {"text": text, "candidates": found,
                 "notice": "اعداد OCR ممکن است اشتباه باشند؛ قبل از تحلیل، همه مقادیر را با برگه اصلی تطبیق دهید."},
                headers={"Server-Timing": f"ocr;dur={elapsed_ms:.1f}"}
            )
    except HTTPException:
        raise
    except (OSError, ValueError):
        raise HTTPException(400, "تصویر خوانا نیست یا OCR در دسترس نیست.")
    except subprocess.TimeoutExpired:
        raise HTTPException(503, "خواندن تصویر بیش از زمان مجاز طول کشید. لطفاً تصویر واضح‌تر یا کم‌حجم‌تر را امتحان کنید.")
    except subprocess.SubprocessError:
        raise HTTPException(503, "خواندن تصویر کامل نشد. لطفاً دوباره تلاش کنید.")
    finally:
        OCR_LOCK.release()

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    previous_topic: str = Field(default="", max_length=32)

@app.post("/api/chat")
def chat(request: ChatRequest):
    message = request.message.strip()
    if not message:
        raise HTTPException(400, "لطفاً سؤال خود را وارد کنید.")
    return get_answer(message, request.previous_topic)
