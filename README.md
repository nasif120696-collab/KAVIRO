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
