<div align="center">

<!-- Official KAVIRO Logo Banner -->
<img src="./Logo.png" alt="KAVIRO Logo" width="420" style="border-radius: 18px;" />

<br/><br/>

<!-- Animated 3D-Style Typing Header -->
<img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=700&size=28&duration=3000&pause=1000&color=991B1B&center=true&vCenter=true&width=780&lines=KAVIRO+%E2%80%A2+Early+Cardiac+Guard;1D-CNN+ECG+Telemetry+%26+Silent+Symptom+Triage;B2B+Diagnostic+Suite+%26+Doctor's+30-Second+Brief" alt="KAVIRO Banner" />

<p align="center">
  <strong>Quiet signs shouldn't go unnoticed. • নীরব লক্ষণগুলো অবহেলা করবেন না।</strong><br/>
  An end-to-end Cardiovascular Screening & Clinical Triage Platform bridging Home Risk Checks, 1D-CNN ECG Waveform Digitization, Diagnostic Center Queues, and Doctor Pre-Consultation Briefs.
</p>

<!-- Live App & Action Buttons -->
<p align="center">
  <a href="https://kaviro-six.vercel.app" target="_blank">
    <img src="https://img.shields.io/badge/🌐_Live_Web_App-kaviro--six.vercel.app-991B1B?style=for-the-badge" alt="Live Demo" />
  </a>
  <a href="https://github.com/nasif120696-collab" target="_blank">
    <img src="https://img.shields.io/badge/GitHub-nasif120696--collab-1E293B?style=for-the-badge&logo=github" alt="GitHub Profile" />
  </a>
</p>

<!-- Tech Stack & Status Badges -->
<p align="center">
  <img src="https://img.shields.io/badge/Backend-FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white" />
  <img src="https://img.shields.io/badge/Deep%20Learning-TensorFlow%201D--CNN-FF6F00?style=for-the-badge&logo=tensorflow&logoColor=white" />
  <img src="https://img.shields.io/badge/Cloud-Firebase%20Auth%20%26%20Firestore-FFCA28?style=for-the-badge&logo=firebase&logoColor=black" />
  <img src="https://img.shields.io/badge/Frontend-HTML5%20%7C%20Vanilla%20JS-1E293B?style=for-the-badge&logo=javascript&logoColor=white" />
  <img src="https://img.shields.io/badge/Language-English%20%2B%20%E0%A6%AC%E0%A6%BE%E0%A6%82%E0%A6%B2%E0%A6%BE-991B1B?style=for-the-badge" />
</p>

> ⚠️ **Clinical Safety & Regulatory Disclaimer:** KAVIRO is a **preliminary screening and clinical workflow aid, not a medical diagnosis**. All scores and triage summaries must be verified by a licensed physician with a standard 12-lead ECG and clinical evaluation. In an emergency, call **999** immediately.

</div>

---

## 🌐 Live Deployment

* **Production Web Portal:** [https://kaviro-six.vercel.app](https://kaviro-six.vercel.app)
* **Local AI Inference Engine:** FastAPI (`http://127.0.0.1:8000` / Interactive Swagger UI at `/docs`)

---

## 🧭 System Architecture & 3D Data Pipeline

```mermaid
flowchart LR
    subgraph Client ["🌐 Bilingual Web & B2B Portal (kaviro-six.vercel.app)"]
        QC["❤️ 3-Step Quick Check<br/>(Silent Symptoms + Body Map)"]
        ECG["📈 Clinic ECG Scanner<br/>(CSV / TXT / PDF / Image)"]
        MED["💊 Meds & Lab Vault<br/>(BD Brands + Refill Tracker)"]
        EMG["🚨 Emergency Responder<br/>(Geo-Hospital + 60m Timer)"]
        B2B["🏥 Diagnostic & Doctor Suite<br/>(Live Queue + 30s Brief)"]
    end

    subgraph Engine ["⚙️ FastAPI AI Engine (app.py)"]
        PRES["Present Risk Scaler & ML"]
        DIGI["Waveform Digitizer<br/>(PyMuPDF + Grid Suppression)"]
        CNN1["1D-CNN Past Scar (PTB)"]
        CNN2["1D-CNN Future Rhythm (MIT-BIH)"]
        NLP["Report & BD Medicine NLP"]
        TTS["Offline Bangla TTS (eSpeak NG)"]
    end

    subgraph Cloud ["☁️ Firebase Cloud (kaviro-a2c7a)"]
        AUTH["Firebase Authentication"]
        DB["Cloud Firestore<br/>(diagnostic_cases & screening_summaries)"]
        ANA["Firebase Analytics"]
    end

    QC --> PRES
    ECG --> DIGI --> CNN1 & CNN2
    MED --> NLP
    QC --> TTS
    B2B <--> DB
    Client <--> AUTH & ANA

Core & Commercial (B2B / B2C) Features🩺 Consumer & Patient Screening ModulesModuleCapabilitiesTechnical Highlights1. 3-Step Quick CheckEvaluates profile habits (Age, BP, Diabetes, Smoker) and silent symptoms (gastric burning unrelieved by antacids, cold sweat, post-fever fatigue, NSAID use) with an interactive anatomical body map.Scikit-learn present_model.pkl + present_scaler.pkl + Zone Audio (goodzone, watchoutzone, riskzone) + Offline Bangla TTS (/tts).2. Clinic ECG AnalyzerAccepts raw 187-sample CSV/TXT exports, text-based PDFs, scanned PDFs, or smartphone photos of paper ECG strips.Red-grid suppression, median ink waveform tracing (_digitize_ecg_image), blur detection (ImageFilter.FIND_EDGES), and dual TensorFlow .h5 1D-CNN inference.3. Meds & Labs IntelligenceSearches Bangladeshi cardiac brand & generic medicines, parses lab text/PDFs, and tracks 15/30-day pharmacy refill schedules.Real-time autocomplete (/suggest/medicine), medicines_200.csv lookup, and report_nlp_model.pkl fallback classification.4. Emergency Cardiac CareOne-tap 999 call, live geolocation hospital finder with regional fallback, Google Maps routing, and a 60-minute Golden Hour countdown.Overpass API (/hospitals/nearby) with resilient local Khulna cardiac hospital fallback.🏢 B2B SaaS & Clinical Revenue ModulesModuleTarget BuyerWorkflow & Value Proposition5. Diagnostic Center DashboardDiagnostic Labs & ClinicsTechnicians log patient tokens, silent symptoms, and ECG files into a real-time Firestore triage queue (diagnostic_cases), auto-flagging Priority Review cases ($\ge 50\%$ risk).6. Doctor’s Assistant: "30-Second Brief"Cardiologists & Outpatient ChambersConverts queued patient intake, medications, and 1D-CNN ECG flags into a printable 1-page Pre-Consultation Brief, saving 2–3 minutes per patient consultation.7. Family Profile & Trend VaultFamilies & CaregiversStores longitudinal screening summaries per family member in Firestore (screening_summaries) to track symptom and score changes over time.🛠️ Project StructurePlaintextKAVIRO/
├── Logo.png                # Official KAVIRO brand mark
├── index.html              # Vercel production entrypoint (synced with KAVIRO.html)
├── KAVIRO.html             # Complete bilingual SPA + Diagnostic & Doctor B2B Portal UI
├── bridge.js               # API client, medicine autocomplete, file upload & error bridge
├── firebase-init.js        # Firebase v11 SDK (Auth, Analytics, Firestore queue & summaries)
├── app.py                  # FastAPI backend, ECG image/PDF digitizer, 1D-CNN & TTS endpoints
├── Models/
│   ├── present_model.pkl
│   ├── present_scaler.pkl
│   ├── report_nlp_model.pkl
│   ├── past_ecg_model.h5
│   ├── future_rhythm_model.h5
│   └── medicines_200.csv
└── README.md
🚀 Quick Start (Local Development)1. Clone & Set Up Virtual EnvironmentBashgit clone [https://github.com/nasif120696-collab/kaviro.git](https://github.com/nasif120696-collab/kaviro.git)
cd kaviro
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux/macOS:
source .venv/bin/activate
2. Install DependenciesBashpip install fastapi uvicorn numpy pandas scikit-learn joblib tensorflow pillow pypdf pymupdf python-multipart
(Optional) Install eSpeak NG with the Bengali (bn) voice pack for offline Bangla voice summaries (/tts).3. Launch the ServerBashuvicorn app:app --reload --host 127.0.0.1 --port 8000
Open http://127.0.0.1:8000 in your browser (interactive API docs available at http://127.0.0.1:8000/docs).🔌 API Endpoints OverviewMethodEndpointDescriptionGET/Serves the bilingual KAVIRO.html interfacePOST/predict/presentComputes present cardiovascular screening risk from symptom featuresPOST/predict/ecgDigitizes CSV/TXT/PDF/Image ECGs and runs dual 1D-CNN models (past_scar_percent, future_rhythm_percent)POST/predict/reportMatches BD cardiac medicines or classifies lab/clinical report textGET/suggest/medicine?q=Returns real-time generic + Bangladeshi brand medicine suggestionsGET/hospitals/nearbyQueries Overpass API for nearby cardiac hospitals with fallback supportPOST/ttsSynthesizes offline Bengali WAV audio via eSpeak NG
