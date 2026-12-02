from __future__ import annotations

import io
import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
from concurrent.futures import Future, TimeoutError as FutureTimeoutError
from pathlib import Path
from threading import Lock
from time import monotonic
from typing import Optional
from urllib.parse import urlencode
from urllib.request import Request, urlopen

import joblib
import numpy as np
import pandas as pd
import pypdf
import tensorflow as tf
from PIL import Image, ImageFilter, ImageOps
try:
    import fitz  # PyMuPDF: renders scanned PDF pages for ECG chart processing
except ImportError:
    fitz = None
from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------
# Paths and application setup
# ---------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
MODELS_DIR = BASE_DIR / "Models"

app = FastAPI(title="KAVIRO AI Engine")
logger = logging.getLogger(__name__)
_HOSPITAL_CACHE_TTL = 900
_HOSPITAL_REQUEST_WAIT_TIMEOUT = 32
_hospital_cache: dict[tuple[float, float], tuple[float, dict[str, object]]] = {}
_hospital_requests: dict[
    tuple[float, float], Future[tuple[dict[str, object], bool]]
] = {}
_hospital_requests_lock = Lock()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For production, replace "*" with your frontend domain.
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def model_path(filename: str) -> str:
    path = MODELS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Required model file was not found: {path}")
    return str(path)


def espeak_ng_path() -> Optional[str]:
    configured_path = os.environ.get("ESPEAK_NG_PATH")
    if configured_path:
        candidate = Path(configured_path).expanduser()
        return str(candidate) if candidate.is_file() else None

    executable = shutil.which("espeak-ng") or shutil.which("espeak-ng.exe")
    if executable:
        return executable

    if os.name == "nt":
        candidates = (
            Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
            / "eSpeak NG"
            / "espeak-ng.exe",
            Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"))
            / "eSpeak NG"
            / "espeak-ng.exe",
        )
        for candidate in candidates:
            if candidate.is_file():
                return str(candidate)

    return None


def synthesize_bangla_wav(text: str) -> bytes:
    executable = espeak_ng_path()
    if not executable:
        raise HTTPException(
            status_code=503,
            detail=(
                "Offline Bangla voice is not installed. Install eSpeak NG with "
                "the Bengali (bn) voice, or set ESPEAK_NG_PATH to espeak-ng.exe. "
                "• Offline বাংলা voice ইনস্টল করা নেই। Bengali (bn) voice-সহ "
                "eSpeak NG ইনস্টল করুন।"
            ),
        )

    with tempfile.TemporaryDirectory(prefix="kaviro-tts-") as temp_dir:
        wav_path = Path(temp_dir) / "summary.wav"
        try:
            result = subprocess.run(
                [
                    executable,
                    "-v",
                    "bn",
                    "-s",
                    "145",
                    "-b",
                    "1",
                    "-w",
                    str(wav_path),
                ],
                input=text,
                encoding="utf-8",
                capture_output=True,
                timeout=20,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise HTTPException(
                status_code=504,
                detail="Bangla voice generation timed out. • বাংলা voice তৈরি হতে সময় বেশি লাগছে।",
            ) from exc
        except OSError as exc:
            raise HTTPException(
                status_code=503,
                detail=f"Could not start eSpeak NG: {exc}",
            ) from exc

        if result.returncode != 0 or not wav_path.is_file():
            raise HTTPException(
                status_code=503,
                detail=(
                    "eSpeak NG could not synthesize Bengali. Check that the "
                    "Bengali (bn) voice is installed. • eSpeak NG বাংলা voice "
                    "তৈরি করতে পারেনি; Bengali (bn) voice ইনস্টল আছে কি না দেখুন।"
                ),
            )

        audio = wav_path.read_bytes()
        if len(audio) < 44:
            raise HTTPException(
                status_code=500,
                detail="eSpeak NG returned an invalid audio file.",
            )
        return audio


# Load required models at startup. If a file is missing or incompatible,
# the server will show a clear startup error instead of failing later.
present_model = joblib.load(model_path("present_model.pkl"))
present_scaler = joblib.load(model_path("present_scaler.pkl"))
report_nlp_model = joblib.load(model_path("report_nlp_model.pkl"))

past_ecg_model = tf.keras.models.load_model(
    model_path("past_ecg_model.h5"),
    compile=False,
)
future_rhythm_model = tf.keras.models.load_model(
    model_path("future_rhythm_model.h5"),
    compile=False,
)

try:
    meds_df = pd.read_csv(MODELS_DIR / "medicines_200.csv").fillna("")
except (FileNotFoundError, pd.errors.EmptyDataError, pd.errors.ParserError):
    meds_df = pd.DataFrame()


# ---------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------

def is_image_blurry(
    raw_bytes: bytes,
    threshold: float = 18.0,
) -> tuple[bool, str]:
    """Basic image-quality check. This does not verify ECG authenticity."""
    try:
        with Image.open(io.BytesIO(raw_bytes)) as source:
            img = source.convert("L")

        if img.width < 180 or img.height < 180:
            return True, (
                "Photo is too small or unclear. Please upload a clearer image. "
                "ছবিটি অস্পষ্ট বা খুব ছোট। অনুগ্রহ করে পরিষ্কার ছবি দিন।"
            )

        edges = img.filter(ImageFilter.FIND_EDGES)
        sharpness = float(np.var(np.asarray(edges, dtype=np.float32)))

        if sharpness < threshold:
            return True, (
                "Photo is blurry. Please upload a clearer image. "
                "ছবিটি ঝাপসা। অনুগ্রহ করে পরিষ্কার ছবি দিন।"
            )

        return False, ""

    except Exception:
        return True, "The uploaded file is not a valid image."


def normalize_signal(values: np.ndarray, target_length: int = 187) -> np.ndarray:
    """Clean, normalize, and resize a one-dimensional signal for the ECG models."""
    arr = np.asarray(values, dtype=np.float32).reshape(-1)
    arr = arr[np.isfinite(arr)]

    if arr.size < 10:
        raise ValueError(
            "Not enough numeric ECG data. Please upload a valid ECG CSV/TXT "
            "or a text-based PDF containing the ECG values."
        )

    arr = arr[:target_length]

    max_abs = float(np.max(np.abs(arr))) if arr.size else 0.0
    if max_abs > 0:
        arr = arr / max_abs

    if arr.size < target_length:
        arr = np.pad(arr, (0, target_length - arr.size))

    return arr.astype(np.float32)


def extract_numbers(text: str) -> np.ndarray:
    """Extract numeric values from text."""
    matches = re.findall(r"[-+]?(?:\d*\.\d+|\d+)", text or "")
    if not matches:
        return np.array([], dtype=np.float32)

    values = []
    for item in matches:
        try:
            number = float(item)
            if np.isfinite(number):
                values.append(number)
        except ValueError:
            continue

    return np.asarray(values, dtype=np.float32)


def _trace_ecg_strip(roi: np.ndarray) -> tuple[np.ndarray, float, float]:
    """Trace dark waveform ink in one horizontal ECG strip."""
    valid_x = []
    trace_y = []
    max_ink_per_column = max(8, int(roi.shape[0] * 0.22))

    for col in range(roi.shape[1]):
        ys = np.flatnonzero(roi[:, col] < 145)
        if 0 < ys.size <= max_ink_per_column:
            valid_x.append(col)
            trace_y.append(float(np.median(ys)))

    coverage = len(valid_x) / max(1, roi.shape[1])
    if coverage < 0.55:
        raise ValueError("Not enough continuous waveform pixels were found.")

    x_all = np.arange(roi.shape[1], dtype=np.float32)
    y_trace = np.interp(x_all, np.asarray(valid_x), np.asarray(trace_y))

    window = min(len(y_trace), max(15, (len(y_trace) // 18) | 1))
    if window % 2 == 0:
        window -= 1
    kernel = np.ones(window, dtype=np.float32) / window
    baseline = np.convolve(y_trace, kernel, mode="same")
    signal = baseline - y_trace
    variation = float(np.std(signal))
    if not np.isfinite(signal).all() or variation < 0.7:
        raise ValueError("The waveform is too flat or noisy to trace.")

    return signal.astype(np.float32), coverage, variation


def _digitize_ecg_image(image: Image.Image) -> tuple[np.ndarray, float]:
    """Find a waveform strip, suppress its colored grid, and trace the signal."""
    image = ImageOps.exif_transpose(image).convert("RGB")
    if image.height > image.width:
        image = image.rotate(90, expand=True)

    rgb = np.asarray(image, dtype=np.uint8)
    red, green, blue = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    gray = np.asarray(image.convert("L"), dtype=np.uint8).copy()

    red_grid = (red > green * 1.12) & (red > blue * 1.08) & (red > 130)
    gray[red_grid] = 255

    height, width = gray.shape
    if width < 180 or height < 40:
        raise ValueError("The ECG image is too small to trace.")

    x0, x1 = int(width * 0.04), int(width * 0.98)
    strip_height = min(height, max(24, int(height * 0.13)))
    step = max(1, strip_height // 3)
    starts = list(range(0, height - strip_height + 1, step))
    last_start = height - strip_height
    if not starts or starts[-1] != last_start:
        starts.append(last_start)

    candidates = []
    errors = []
    for y0 in starts:
        roi = gray[y0:y0 + strip_height, x0:x1]
        try:
            signal, coverage, variation = _trace_ecg_strip(roi)
        except ValueError as exc:
            errors.append(str(exc))
            continue

        ink_density = float(np.mean(roi < 145))
        lower_strip_bias = 1.0 + 0.15 * ((y0 + strip_height / 2) / height)
        quality = coverage * variation * max(0.1, 1.0 - 4.0 * ink_density)
        candidates.append((quality * lower_strip_bias, coverage, signal))

    if not candidates:
        detail = errors[0] if errors else "No readable waveform strip was found."
        raise ValueError(
            f"{detail} Upload a clear, straight ECG image or the original digital ECG export."
        )

    candidates.sort(key=lambda item: item[0], reverse=True)
    _, coverage, signal = candidates[0]
    positions = np.linspace(0, len(signal) - 1, 187)
    samples = np.interp(positions, np.arange(len(signal)), signal)
    return samples.astype(np.float32), coverage


def _digitize_ecg_page(page: fitz.Page) -> tuple[np.ndarray, float]:
    """Render a scanned PDF page and trace its strongest ECG strip."""
    pix = page.get_pixmap(matrix=fitz.Matrix(2.5, 2.5), alpha=False)
    image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
    return _digitize_ecg_image(image)


def extract_signal_from_pdf(raw_bytes: bytes) -> np.ndarray:
    """Read embedded numeric samples or trace a waveform from scanned pages."""
    # First try real numeric samples embedded in a text-based PDF.
    try:
        reader = pypdf.PdfReader(io.BytesIO(raw_bytes))
        pdf_text = "\n".join(page.extract_text() or "" for page in reader.pages)
        values = extract_numbers(pdf_text)
        # Require a full model-length series. A few printed measurements
        # (HR, PR, QRS, QT, etc.) are not an ECG waveform.
        if values.size >= 187:
            return normalize_signal(values)
    except Exception:
        pass

    # Scanned PDF: render every page and select the page with the strongest
    # trace coverage. This avoids using printed HR/PR/QRS numbers as waveform.
    if fitz is None:
        raise ValueError(
            "Scanned ECG PDF support requires PyMuPDF. Install it with: pip install pymupdf"
        )
    try:
        document = fitz.open(stream=raw_bytes, filetype="pdf")
        if len(document) == 0:
            raise ValueError("The PDF contains no pages.")

        candidates = []
        errors = []
        for page in document:
            try:
                signal, coverage = _digitize_ecg_page(page)
                candidates.append((coverage, signal))
            except ValueError as exc:
                errors.append(str(exc))

        if not candidates:
            detail = errors[0] if errors else "No readable ECG waveform was found."
            raise ValueError(detail)

        candidates.sort(key=lambda item: item[0], reverse=True)
        return normalize_signal(candidates[0][1])
    except fitz.FileDataError as exc:
        raise ValueError(f"Could not render this PDF: {exc}") from exc


def extract_signal_from_image(raw_bytes: bytes) -> np.ndarray:
    """Trace an ECG waveform image into the 187-value model input."""
    try:
        with Image.open(io.BytesIO(raw_bytes)) as source:
            signal, _ = _digitize_ecg_image(source)
    except (OSError, ValueError) as exc:
        raise ValueError(f"Could not read an ECG waveform from this image: {exc}") from exc

    return normalize_signal(signal)


def extract_signal_from_csv_or_txt(raw_bytes: bytes) -> np.ndarray:
    text = raw_bytes.decode("utf-8-sig", errors="ignore").strip()
    if not text:
        raise ValueError("The uploaded CSV/TXT file is empty.")

    # Read all numeric cells, not only the first row. This supports CSV files
    # with a header as well as plain numeric TXT files.
    try:
        frame = pd.read_csv(
            io.StringIO(text),
            header=None,
            sep=None,
            engine="python",
            comment="#",
        )
        numeric = frame.apply(pd.to_numeric, errors="coerce").to_numpy().ravel()
        numeric = numeric[np.isfinite(numeric)]
    except Exception:
        numeric = extract_numbers(text)

    if numeric.size < 10:
        numeric = extract_numbers(text)

    return normalize_signal(numeric)


def predict_ecg_models(signal: np.ndarray) -> dict:
    model_input = np.asarray(signal, dtype=np.float32).reshape(1, 187, 1)

    past_prediction = np.asarray(
        past_ecg_model.predict(model_input, verbose=0)
    ).reshape(-1)

    future_prediction = np.asarray(
        future_rhythm_model.predict(model_input, verbose=0)
    ).reshape(-1)

    if past_prediction.size == 0 or future_prediction.size == 0:
        raise ValueError("The ECG model returned an empty prediction.")

    # Preserve the class interpretation used in your original app.py.
    past_risk = (
        (1.0 - float(past_prediction[0])) * 100.0
        if past_prediction.size > 1
        else float(past_prediction[0]) * 100.0
    )
    future_risk = (
        (1.0 - float(future_prediction[0])) * 100.0
        if future_prediction.size > 1
        else float(future_prediction[0]) * 100.0
    )

    return {
        "past_scar_percent": round(float(np.clip(past_risk, 0.0, 100.0)), 1),
        "future_rhythm_percent": round(
            float(np.clip(future_risk, 0.0, 100.0)), 1
        ),
    }


def find_medicine_matches(query: str) -> pd.DataFrame:
    if meds_df.empty or not query.strip():
        return pd.DataFrame()

    required_columns = {"generic_name", "brand_names_bd"}
    if not required_columns.issubset(meds_df.columns):
        return pd.DataFrame()

    search = query.strip().lower()
    mask = (
        meds_df["generic_name"].astype(str).str.lower().str.contains(
            search, regex=False, na=False
        )
        | meds_df["brand_names_bd"].astype(str).str.lower().str.contains(
            search, regex=False, na=False
        )
    )
    return meds_df[mask]


# ---------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------

class QuickCheckInput(BaseModel):
    features: list[float] = Field(min_length=1)


class SpeechInput(BaseModel):
    text: str = Field(min_length=1, max_length=1200)


class HospitalSearchInput(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lon: float = Field(ge=-180, le=180)


# ---------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------

@app.get("/")
def serve_ui():
    html_path = BASE_DIR / "index.html"
    if not html_path.exists():
        raise HTTPException(status_code=404, detail="index.html was not found.")
    return FileResponse(str(html_path))


@app.get("/bridge.js")
def serve_bridge():
    bridge_path = BASE_DIR / "bridge.js"
    if not bridge_path.exists():
        raise HTTPException(status_code=404, detail="bridge.js was not found.")
    return FileResponse(str(bridge_path), media_type="application/javascript")


@app.get("/firebase-init.js")
def serve_firebase_init():
    firebase_path = BASE_DIR / "firebase-init.js"
    if not firebase_path.exists():
        raise HTTPException(status_code=404, detail="firebase-init.js was not found.")
    return FileResponse(str(firebase_path), media_type="application/javascript")


def _fetch_google_nearby_hospitals(
    lat: float, lon: float, api_key: str
) -> dict[str, object]:
    request_data = json.dumps(
        {
            "includedTypes": ["hospital"],
            "maxResultCount": 20,
            "rankPreference": "DISTANCE",
            "regionCode": "BD",
            "languageCode": "en",
            "locationRestriction": {
                "circle": {
                    "center": {"latitude": lat, "longitude": lon},
                    "radius": 10000,
                }
            },
        }
    ).encode("utf-8")
    request = Request(
        "https://places.googleapis.com/v1/places:searchNearby",
        data=request_data,
        headers={
            "Content-Type": "application/json",
            "X-Goog-Api-Key": api_key,
            "X-Goog-FieldMask": "places.displayName,places.location",
        },
    )
    with urlopen(request, timeout=8) as response:
        payload = json.load(response)
    if not isinstance(payload, dict) or not isinstance(payload.get("places", []), list):
        raise ValueError("Google Places response has an invalid places list.")

    elements = []
    for place in payload.get("places", []):
        if not isinstance(place, dict):
            continue
        display_name = place.get("displayName")
        location = place.get("location")
        name = display_name.get("text") if isinstance(display_name, dict) else None
        if not isinstance(name, str) or not isinstance(location, dict):
            continue
        try:
            place_lat = float(location["latitude"])
            place_lon = float(location["longitude"])
        except (KeyError, TypeError, ValueError):
            continue
        if not (-90 <= place_lat <= 90 and -180 <= place_lon <= 180):
            continue
        elements.append(
            {
                "tags": {"name": name},
                "center": {"lat": place_lat, "lon": place_lon},
            }
        )

    return {"elements": elements, "source": "Google Maps"}


def _fetch_nearby_hospitals(
    lat: float, lon: float
) -> tuple[dict[str, object], bool]:
    api_key = os.environ.get("GOOGLE_MAPS_API_KEY", "").strip()
    if api_key:
        try:
            result = _fetch_google_nearby_hospitals(lat, lon, api_key)
            if result["elements"]:
                return result, False
        except (OSError, ValueError) as exc:
            logger.warning("Google Places hospital search failed: %s", exc)

    providers = (
        ("https://overpass.openstreetmap.fr/api/interpreter", "GET", 10, 3000, 9),
        ("https://maps.mail.ru/osm/tools/overpass/api/interpreter", "GET", 6, 8000, 5),
        ("https://overpass-api.de/api/interpreter", "POST", 6, 8000, 5),
    )
    saw_empty_result = False

    for endpoint, method, timeout, radius, query_timeout in providers:
        query = (
            f'[out:json][timeout:{query_timeout}];nwr["amenity"="hospital"]'
            f'(around:{radius},{lat:.6f},{lon:.6f});out center tags qt;'
        )
        encoded_query = urlencode({"data": query})
        request_url = f"{endpoint}?{encoded_query}" if method == "GET" else endpoint
        body = None if method == "GET" else encoded_query.encode("utf-8")
        request = Request(
            request_url,
            data=body,
            headers={
                "Accept": "application/json",
                "User-Agent": "KAVIRO/1.0",
            },
        )
        try:
            with urlopen(request, timeout=timeout) as response:
                payload = json.load(response)
            if not isinstance(payload, dict) or not isinstance(
                payload.get("elements"), list
            ) or payload.get("remark"):
                raise ValueError("Overpass response has no elements list.")
            if not payload["elements"]:
                saw_empty_result = True
                continue
            return {"elements": payload["elements"], "source": "OpenStreetMap"}, True
        except (OSError, ValueError) as exc:
            logger.warning("Hospital search provider %s failed: %s", endpoint, exc)

    if saw_empty_result:
        return {"elements": [], "source": "OpenStreetMap"}, True

    raise HTTPException(
        status_code=502,
        detail="Nearby hospital search services are unavailable.",
    )


@app.post("/hospitals/nearby")
def nearby_hospitals(search: HospitalSearchInput):
    key = (round(search.lat, 3), round(search.lon, 3))
    now = monotonic()

    with _hospital_requests_lock:
        cached = _hospital_cache.get(key)
        if cached and now - cached[0] < _HOSPITAL_CACHE_TTL:
            return cached[1]
        if cached:
            _hospital_cache.pop(key, None)

        pending = _hospital_requests.get(key)
        if pending is None:
            is_request_owner = True
            pending = Future()
            _hospital_requests[key] = pending
        else:
            is_request_owner = False

    if not is_request_owner:
        try:
            result, _cacheable = pending.result(
                timeout=_HOSPITAL_REQUEST_WAIT_TIMEOUT
            )
            return result
        except FutureTimeoutError as exc:
            raise HTTPException(
                status_code=504,
                detail="Nearby hospital search is taking too long.",
            ) from exc

    try:
        result, cacheable = _fetch_nearby_hospitals(search.lat, search.lon)
        if cacheable:
            with _hospital_requests_lock:
                _hospital_cache[key] = (monotonic(), result)
        pending.set_result((result, cacheable))
        return result
    except HTTPException as exc:
        pending.set_exception(exc)
        raise
    finally:
        if not pending.done():
            pending.set_exception(
                HTTPException(
                    status_code=500,
                    detail="Nearby hospital search could not be completed.",
                )
            )
        with _hospital_requests_lock:
            if _hospital_requests.get(key) is pending:
                _hospital_requests.pop(key, None)


@app.get("/audio/{filename}")
def serve_zone_audio(filename: str):
    audio_files = {
        "goodzone.mp3": BASE_DIR / "goodzone.mp3",
        "watchoutzone.mp3": BASE_DIR / "watchoutzone.mp3",
        "riskzone.mp3": BASE_DIR / "riskzone.mp3",
    }
    audio_path = audio_files.get(filename)
    if audio_path is None or not audio_path.is_file():
        raise HTTPException(status_code=404, detail="Zone audio file was not found.")
    return FileResponse(str(audio_path), media_type="audio/mpeg")


@app.post("/tts")
def text_to_speech(data: SpeechInput):
    text = data.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Speech text cannot be empty.")
    return Response(
        content=synthesize_bangla_wav(text),
        media_type="audio/wav",
        headers={"Cache-Control": "no-store"},
    )


@app.get("/suggest/medicine")
def suggest_medicine(q: str = Query(default="")):
    query = q.strip()
    if not query or meds_df.empty:
        return {"suggestions": []}

    matches = find_medicine_matches(query)
    seen: set[str] = set()
    suggestions: list[str] = []

    for _, row in matches.iterrows():
        generic = str(row.get("generic_name", "")).strip()
        brands = str(row.get("brand_names_bd", "")).strip()

        if not generic:
            continue

        label = f"{generic} ({brands})" if brands else generic
        if label not in seen:
            seen.add(label)
            suggestions.append(label)

        if len(suggestions) >= 8:
            break

    return {"suggestions": suggestions}


@app.post("/predict/present")
def predict_present(data: QuickCheckInput):
    try:
        arr = np.asarray(data.features, dtype=float).reshape(1, -1)

        expected_features = int(
            getattr(present_scaler, "n_features_in_", arr.shape[1])
        )

        if arr.shape[1] < expected_features:
            arr = np.pad(
                arr,
                ((0, 0), (0, expected_features - arr.shape[1])),
            )
        elif arr.shape[1] > expected_features:
            arr = arr[:, :expected_features]

        scaled = present_scaler.transform(arr)

        if hasattr(present_model, "predict_proba"):
            probability = float(present_model.predict_proba(scaled)[0][-1])
        else:
            probability = float(np.asarray(present_model.predict(scaled)).reshape(-1)[0])

        # If the model returns a probability, convert it to a percentage.
        if 0.0 <= probability <= 1.0:
            probability *= 100.0

        return {"risk_percent": round(float(np.clip(probability, 0, 100)), 1)}

    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Present-risk prediction failed: {exc}")


@app.post("/predict/ecg")
async def predict_ecg(file: UploadFile = File(...)):
    filename = (file.filename or "").lower()
    raw = await file.read()

    if not raw:
        raise HTTPException(status_code=400, detail="The uploaded file is empty.")

    try:
        if filename.endswith((".jpg", ".jpeg", ".png", ".webp")):
            blurry, message = is_image_blurry(raw)
            if blurry:
                raise HTTPException(status_code=400, detail=message)
            signal = extract_signal_from_image(raw)

        elif filename.endswith(".pdf"):
            signal = extract_signal_from_pdf(raw)

        elif filename.endswith((".txt", ".csv")):
            signal = extract_signal_from_csv_or_txt(raw)

        else:
            raise HTTPException(
                status_code=400,
                detail=(
                    "Unsupported file format. Upload CSV, TXT, PDF, JPG, "
                    "JPEG, PNG, or WEBP."
                ),
            )

        return predict_ecg_models(signal)

    except HTTPException:
        raise
    except (ValueError, pypdf.errors.PdfReadError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"ECG prediction failed. Check the model input format. Details: {exc}",
        )


@app.post("/predict/report")
async def predict_report(
    text: str = Form(default=""),
    file: Optional[UploadFile] = File(default=None),
):
    content = text.strip()

    if file is not None:
        raw = await file.read()
        filename = (file.filename or "").lower()

        if not raw:
            raise HTTPException(status_code=400, detail="The uploaded file is empty.")

        if filename.endswith((".jpg", ".jpeg", ".png", ".webp")):
            blurry, message = is_image_blurry(raw)
            if blurry:
                raise HTTPException(status_code=400, detail=message)

            # Image OCR is not implemented here. Do not classify an empty
            # image as a medicine or silently insert a default drug name.
            raise HTTPException(
                status_code=400,
                detail=(
                    "Image text extraction is not configured yet. "
                    "Please type the report text or upload a text-based PDF."
                ),
            )

        elif filename.endswith(".pdf"):
            try:
                reader = pypdf.PdfReader(io.BytesIO(raw))
                extracted = "\n".join(
                    page.extract_text() or "" for page in reader.pages
                )
                content = f"{content}\n{extracted}".strip()
            except Exception as exc:
                raise HTTPException(
                    status_code=400,
                    detail=f"Could not read the PDF: {exc}",
                )

        elif filename.endswith((".txt", ".csv")):
            content = (
                f"{content}\n{raw.decode('utf-8-sig', errors='ignore')}"
            ).strip()

        else:
            raise HTTPException(
                status_code=400,
                detail="Upload a PDF, TXT, CSV, or supported image file.",
            )

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Enter report text or upload a text-based report file.",
        )

    # Try the medicine database first.
    clean_query = content.split("(")[0].strip().lower()
    medicine_hits = find_medicine_matches(clean_query)

    if not medicine_hits.empty:
        row = medicine_hits.iloc[0]
        summary = (
            f"{row.get('generic_name', '')} ({row.get('drug_class', '')})\n"
            f"• BD Brands: {row.get('brand_names_bd', '')}\n"
            f"• Used for: {row.get('primary_indication', '')}\n"
            f"• How it works: {row.get('mechanism_of_action', '')}\n"
            f"• Warnings: {row.get('common_side_effects', '')} | "
            f"{row.get('contraindications_warnings', '')}"
        )
        return {"category": summary, "confidence": 98.5}

    try:
        prediction = str(report_nlp_model.predict([content])[0])
        confidence = 85.0

        if hasattr(report_nlp_model, "predict_proba"):
            probabilities = report_nlp_model.predict_proba([content])[0]
            confidence = round(float(np.max(probabilities)) * 100.0, 1)

        return {"category": prediction, "confidence": confidence}

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Report classification failed: {exc}",
        )
