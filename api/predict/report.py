import csv
import json
import logging
from email.parser import BytesParser
from email.policy import default
from functools import lru_cache
from http.server import BaseHTTPRequestHandler
from io import BytesIO
from pathlib import Path

import joblib
from pypdf import PdfReader


BASE_DIR = Path(__file__).resolve().parents[2]
MODELS_DIR = BASE_DIR / "Models"
MAX_REQUEST_SIZE = 4 * 1024 * 1024
logger = logging.getLogger(__name__)


class RequestError(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


@lru_cache(maxsize=1)
def _report_model():
    return joblib.load(MODELS_DIR / "report_nlp_model.pkl")


@lru_cache(maxsize=1)
def _medicine_rows():
    with (MODELS_DIR / "medicines_200.csv").open(
        newline="", encoding="utf-8-sig"
    ) as source:
        return list(csv.DictReader(source))


def _parse_form(content_type, body):
    envelope = (
        b"MIME-Version: 1.0\r\nContent-Type: "
        + content_type.encode("latin-1")
        + b"\r\n\r\n"
        + body
    )
    message = BytesParser(policy=default).parsebytes(envelope)
    if not message.is_multipart():
        raise RequestError("A multipart form with text and/or a file is required.")

    text = ""
    uploaded_file = None
    for part in message.iter_parts():
        name = part.get_param("name", header="content-disposition")
        payload = part.get_payload(decode=True) or b""
        if name == "text":
            charset = part.get_content_charset() or "utf-8"
            try:
                text = payload.decode(charset)
            except (LookupError, UnicodeDecodeError) as exc:
                raise RequestError("Report text must use UTF-8 encoding.") from exc
        elif name == "file":
            uploaded_file = (part.get_filename() or "", payload)
    return text.strip(), uploaded_file


def _medicine_result(content):
    clean_query = content.split("(", 1)[0].strip().casefold()
    if not clean_query:
        return None

    for row in _medicine_rows():
        generic = row.get("generic_name", "")
        brands = row.get("brand_names_bd", "")
        if clean_query not in generic.casefold() and clean_query not in brands.casefold():
            continue
        summary = (
            f"{generic} ({row.get('drug_class', '')})\n"
            f"• BD Brands: {brands}\n"
            f"• Used for: {row.get('primary_indication', '')}\n"
            f"• How it works: {row.get('mechanism_of_action', '')}\n"
            f"• Warnings: {row.get('common_side_effects', '')} | "
            f"{row.get('contraindications_warnings', '')}"
        )
        return {"category": summary, "confidence": 98.5}
    return None


def _predict(text, uploaded_file):
    content = text
    if uploaded_file is not None:
        filename, raw = uploaded_file
        filename = filename.lower()
        if not raw:
            raise RequestError("The uploaded file is empty.")
        if filename.endswith((".jpg", ".jpeg", ".png", ".webp")):
            raise RequestError(
                "Image text extraction is not configured yet. "
                "Please type the report text or upload a text-based PDF."
            )
        if filename.endswith(".pdf"):
            try:
                reader = PdfReader(BytesIO(raw))
                extracted = "\n".join(page.extract_text() or "" for page in reader.pages)
            except Exception as exc:
                raise RequestError(f"Could not read the PDF: {exc}") from exc
            content = f"{content}\n{extracted}".strip()
        elif filename.endswith((".txt", ".csv")):
            content = f"{content}\n{raw.decode('utf-8-sig', errors='ignore')}".strip()
        else:
            raise RequestError("Upload a PDF, TXT, CSV, or supported image file.")

    if not content:
        raise RequestError("Enter report text or upload a text-based report file.")

    medicine_result = _medicine_result(content)
    if medicine_result:
        return medicine_result

    model = _report_model()
    prediction = str(model.predict([content])[0])
    confidence = 85.0
    if hasattr(model, "predict_proba"):
        confidence = round(float(max(model.predict_proba([content])[0])) * 100.0, 1)
    return {"category": prediction, "confidence": confidence}


class handler(BaseHTTPRequestHandler):
    def _send_json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self._send_json(405, {"detail": "Use POST to analyze a report."})

    def do_POST(self):
        try:
            content_length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"detail": "Invalid Content-Length header."})
            return
        if content_length < 1:
            self._send_json(400, {"detail": "A multipart request body is required."})
            return
        if content_length > MAX_REQUEST_SIZE:
            self._send_json(413, {"detail": "The uploaded report must be under 4 MB."})
            return

        try:
            text, uploaded_file = _parse_form(
                self.headers.get("Content-Type", ""),
                self.rfile.read(content_length),
            )
            result = _predict(text, uploaded_file)
        except RequestError as exc:
            self._send_json(exc.status, {"detail": str(exc)})
            return
        except Exception as exc:
            logger.exception("Report classification failed")
            self._send_json(500, {"detail": f"Report classification failed: {exc}"})
            return

        self._send_json(200, result)
