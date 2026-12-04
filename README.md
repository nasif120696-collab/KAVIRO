<div align="center">

<!-- Official Brand Mark -->
<img src="./Logo.png" alt="KAVIRO Logo" width="380" style="border-radius: 18px;" />

<br/><br/>

<!-- Animated 3D-Style Typing Banner -->
<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=700&size=26&duration=3000&pause=1000&color=991B1B&center=true&vCenter=true&width=820&lines=KAVIRO+%E2%80%A2+Early+Cardiac+Guard;1D-CNN+ECG+Telemetry+%26+Silent+Symptom+Triage;B2B+Diagnostic+Queue+%26+Doctor's+30-Second+Brief" alt="KAVIRO Banner" />

<p align="center">
  <strong>Quiet signs shouldn't go unnoticed. • নীরব লক্ষণগুলো অবহেলা করবেন না।</strong><br/>
  <em>A Dual-Sided Cardiovascular Screening & Clinical Triage SaaS bridging At-Home Silent Risk Checks, Smartphone-to-1D-CNN ECG Digitization, Diagnostic Lab Triage Queues, and Doctor Pre-Consultation Briefs.</em>
</p>

<!-- Live Deployment & Repository Links -->
<p align="center">
  <a href="https://kaviro-six.vercel.app" target="_blank">
    <img src="https://img.shields.io/badge/🌐_Live_Web_Portal-kaviro--six.vercel.app-991B1B?style=for-the-badge" alt="Live Demo" />
  </a>
  <a href="https://github.com/nasif120696-collab" target="_blank">
    <img src="https://img.shields.io/badge/Developer-Mushfiqul_Alam_Nasif-1E293B?style=for-the-badge&logo=github" alt="GitHub" />
  </a>
</p>

<!-- Tech Stack Badges -->
<p align="center">
  <img src="https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/Deep_Learning-TensorFlow_1D--CNN-FF6F00?style=for-the-badge&logo=tensorflow&logoColor=white" />
  <img src="https://img.shields.io/badge/CV_&_PDF-PyMuPDF_•_Pillow-2563EB?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Cloud_&_Auth-Firebase_v11-FFCA28?style=for-the-badge&logo=firebase&logoColor=black" />
  <img src="https://img.shields.io/badge/Accessibility-English_+_বাংলা_TTS-7F1D1D?style=for-the-badge" />
</p>

> ⚠️ **Clinical Safety & Regulatory Boundary:** KAVIRO is strictly a **preliminary screening and clinical workflow aid—not a medical diagnosis**. All generated risk scores, waveform flags, and pre-consultation briefs require verification by a licensed cardiologist using a standard 12-lead ECG and clinical workup. In an acute emergency, dial **999** immediately.

</div>

## Local frontend and API

Do not open `index.html` directly as a `file://` URL. Start the backend from
the repository root and visit it over HTTP so API requests can reach it:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8765
```

Open `http://127.0.0.1:8765/` in your browser. If the page was opened as a
local file, KAVIRO also directs API requests to this local server.

## Google Places hospital search

The backend uses Google Places Nearby Search (New) when `GOOGLE_MAPS_API_KEY`
is set. Enable Places API (New) and billing in Google Cloud, and restrict the
key to that API. This request uses the Nearby Search Pro SKU, which is
billable; configure quotas and a budget.

In PowerShell, set the rotated, restricted key and then start the backend:

```powershell
$env:GOOGLE_MAPS_API_KEY = "YOUR_RESTRICTED_API_KEY"
.\.venv\Scripts\python.exe -m uvicorn app:app --host 127.0.0.1 --port 8765
```

The key is read by the backend and must not be added to source files or GitHub.
If Places is unavailable or the key is not configured, the backend falls back
to OpenStreetMap Overpass providers.

## Vercel hospital search

Vercel serves the frontend as a static site and uses
`api/hospitals/nearby.py` for the live-search endpoint. Set
`GOOGLE_MAPS_API_KEY` in the Vercel project under **Settings → Environment
Variables** for Production (and Preview if needed), using a newly rotated key
restricted to Places API (New). Redeploy after saving the variable. Without a
configured key, the endpoint tries OpenStreetMap Overpass providers.

## Vercel prescription and report scan

The `/predict/report` endpoint is routed to `api/predict/report.py`. Vercel
installs the Python dependencies from `requirements.txt` and includes the
report classifier and medicine CSV in the function bundle. Redeploy after
adding these files so the scanner no longer receives a static-site 404.

Text-based PDFs and typed report or medicine queries are supported. Image OCR
is not configured yet; JPG/PNG uploads return a clear message to use a
text-based PDF or type the report instead.

## Updating the medicine catalog

After updating `Models/medicines_200.csv`, retrain the report classifier from
the repository root:

```powershell
.\.venv\Scripts\python.exe train_meds.py
```

The classifier uses `generic_name` as its target. The local backend reads the
CSV and model at startup, so restart it after training; redeploy Vercel to
publish the updated CSV and model there.

## Clinic, camp, and refill tools

The Clinic Kiosk creates a printable, one-page pre-visit summary from the most
recent Quick Check. The Patient ID is used only in the current browser session
and on the printout; it is not sent to Firebase.

Health Camp Mode and Pharmacy Refill Companion require a signed-in Firebase
account. Camp data is limited to aggregate Good/Watch/Risk counts by Camp Code;
patient names and IDs are not saved with those counts. Refill records are
private to the signed-in account. Browser refill notifications require
permission and are checked only while KAVIRO is open.

The Diagnostic & Doctor Portal saves patient details and ECG screening scores
in the `diagnostic_cases` collection. Cases are readable only by the
authenticated account that created them; the original ECG file is not stored
in Firestore. The live queue shows the newest 100 cases for that account.

Before using camp counters, refill records, or diagnostic cases in a deployed
environment, deploy the updated Firestore rules and query index:

```powershell
firebase deploy --only firestore:rules,firestore:indexes
```
---

## 🎯 The Problem & Why KAVIRO Matters

1. **Silent Symptoms Dismissed as "Gastric":** Across South Asia and Bangladesh, early myocardial ischemia and silent cardiac distress frequently present as mild epigastric burning, unexplained fatigue, or post-fever weakness—leading patients to self-medicate with antacids or NSAIDs instead of seeking timely triage.
2. **Paper ECG Bottlenecks in Local Clinics:** Semi-urban diagnostic centers generate thousands of paper/PDF ECG strips daily, yet lack immediate automated waveform screening to prioritize high-risk patients before specialist consultation.
3. **Consultation Time Crunch:** Busy cardiologists spend valuable consultation minutes manually piecing together scattered prescriptions, lab notes, and unorganized symptom histories.

**KAVIRO solves all three in one unified ecosystem**—combining accessible **English + বাংলা** home screening with a **B2B Diagnostic & Doctor Portal**.

---

## 🏗️ End-to-End 3D System Architecture

```mermaid
flowchart TB
    subgraph UserLayer ["1️⃣ Dual-Mode Bilingual Frontend (kaviro-six.vercel.app)"]
        direction LR
        B2C["🏠 Patient & Family Portal<br/>• 3-Step Quick Check + Body Map<br/>• Clinic ECG Upload (CSV/PDF/Photo)<br/>• BD Meds Lookup & Refill Tracker<br/>• 999 & Geo-Hospital Emergency"]
        B2B["🏥 B2B Diagnostic & Doctor Suite<br/>• Diagnostic Desk Live Triage Queue<br/>• Auto Priority Flagging (≥50% Risk)<br/>• Doctor's Pre-Consultation 30s Brief"]
    end

    subgraph APILayer ["2️⃣ FastAPI AI Inference & Digitization Engine (app.py)"]
        direction LR
        ML1["📊 Symptom Risk Model<br/>(StandardScaler + ML Classifier)"]
        CV["🔍 ECG Image & PDF Digitizer<br/>(Red-Grid Suppression + Blur Check)"]
        CNN["🧠 Dual 1D-CNN Models<br/>• PTB Model → Past Silent Scar %<br/>• MIT-BIH Model → Future Rhythm %"]
        NLP["💊 Clinical NLP & Offline TTS<br/>(BD Brand Matcher + eSpeak NG বাংলা)"]
    end

    subgraph CloudLayer ["3️⃣ Firebase Cloud Infrastructure (kaviro-a2c7a)"]
        direction LR
        AUTH["🔐 Firebase Auth<br/>(Patient & Clinic Accounts)"]
        FS["🗄️ Cloud Firestore<br/>(diagnostic_cases & screening_summaries)"]
        ANA["📈 Firebase Analytics<br/>(Clinical Funnel Telemetry)"]
    end

    B2C & B2B <-->|REST / Multipart JSON| ML1 & CV & NLP
    CV --> CNN
    B2C & B2B <-->|Firebase JS SDK v11| AUTH & FS & ANA
