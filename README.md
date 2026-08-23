# 🚦 Signova AI

### *Visual Intelligence for Confusing Signs*

<p align="center">
  <img src="assets/signova_logo.svg" width="140" alt="Signova AI Logo"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/B.Tech-AI%20Capstone-7C3AED?style=for-the-badge"/>
  <img src="https://img.shields.io/badge/Streamlit-1.40+-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white"/>
  <img src="https://img.shields.io/badge/Gemini-2.5%20Flash-4285F4?style=for-the-badge&logo=google"/>
  <img src="https://img.shields.io/badge/OCR-EasyOCR-10B981?style=for-the-badge"/>
  <img src="https://img.shields.io/badge/License-Educational-0EA5E9?style=for-the-badge"/>
</p>

<p align="center">
  <b>🏆 MirAI School of Technology • B.Tech AI Capstone Project 2026</b><br>
  Production-grade multilingual road sign intelligence system powered by Google Gemini Vision AI.
</p>

---

## 🌟 What is Signova AI?

**Signova AI** is an enterprise-style AI application that helps users instantly understand confusing **road signs, parking notices, transit symbols, public warnings, and safety signage**.

Instead of acting like a generic chatbot, the system combines **Computer Vision + OCR + Gemini Vision + Risk Analytics + Multilingual Accessibility** into one intelligent workflow.

Simply upload an image or use your camera, and Signova AI will:

* 🔍 Detect the sign visually
* 🔤 Extract every visible text using OCR
* 🧠 Understand its meaning using Gemini 2.5 Flash Vision
* 🌍 Translate into English, Hindi & Bengali
* ⚠️ Estimate driver risk and possible legal impact
* 🔊 Read the sign aloud in three languages
* 📄 Generate an official one-page AI report

---

# ✨ Key Features

| Feature                             | Description                                                 |
| ----------------------------------- | ----------------------------------------------------------- |
| 🤖 **Gemini Vision AI**             | Multimodal sign understanding using Google Gemini 2.5 Flash |
| 🔤 **OCR + Vision Fusion**          | EasyOCR extracts text before Gemini for higher accuracy     |
| 📷 **Live Camera Support**          | Native `st.camera_input()` with capture & retake workflow   |
| 🌐 **Multilingual AI**              | English · हिन्दी · বাংলা intelligent translation            |
| 🔊 **Voice Assistant**              | Text-to-Speech with downloadable MP3 in 3 languages         |
| ⚡ **Risk Assessment Engine**        | Confidence, risk score, driver impact & fine possibility    |
| 📊 **Professional Dashboard**       | Interactive KPIs, Plotly analytics & trend visualization    |
| 🗺️ **Smart Location Intelligence** | Folium maps with clustering & geographic scan history       |
| 🗄️ **SQLite Persistence**          | Full database with history, analytics & voice logs          |
| 📄 **Enterprise PDF Reports**       | QR verification, structured layout & branding               |
| 📁 **JSON Export**                  | Machine-readable AI analysis for future integration         |

---

## 🌐 Live Demo

**🚀 Streamlit App**  
https://signova-ai-zp5opvprkxwbcpg5mrxyq8.streamlit.app/

**💻 GitHub Repository**  
https://github.com/Arijitsen-ece/signova-ai


# 🎯 Problem Statement

Millions of people encounter unfamiliar traffic signs while travelling, especially in multilingual regions. Traditional navigation apps rarely explain **what the sign actually means**.

Signova AI solves this by providing:

* Plain-English explanations
* Regional language translation
* Visual evidence
* Recommended actions
* Accessibility through voice
* Professional documentation for reporting & learning

---

# 🧠 AI Workflow

```text
             📷 Camera / Upload
                     │
                     ▼
      Image Preprocessing (Pillow)
                     │
                     ▼
      OCR Text Extraction (EasyOCR)
                     │
                     ▼
   Gemini Vision + OCR Context Fusion
                     │
                     ▼
      Structured Pydantic Validation
                     │
                     ▼
        Risk Intelligence Engine
                     │
          ┌──────────┼──────────┐
          ▼          ▼          ▼
     Dashboard    Voice AI    PDF Report
          │          │          │
          └──────────┼──────────┘
                     ▼
          SQLite + JSON Persistence
```

---

# 🏗️ System Architecture

```text
Signova-AI/
│
├── app.py                    # Main Streamlit application
│
├── analyzer.py               # AI pipeline orchestrator
├── gemini_service.py         # Gemini Vision integration
├── image_processor.py        # Image preprocessing
├── ocr_engine.py             # EasyOCR extraction
├── risk_engine.py            # Risk scoring algorithm
├── voice_engine.py           # Multilingual TTS
│
├── prompts.py               # Gemini system prompts
├── models.py                # Pydantic schemas
├── utils.py                 # Database + PDF + Export
│
├── assets/
│   └── signova_logo.svg
│
├── database/
│   ├── signova.db
│   ├── history.json
│   ├── locations.json
│   └── images/
│
├── docs/
├── requirements.txt
├── .env.example
└── README.md
```

## 🏗 System Architecture

```mermaid
flowchart TD

A[📷 Camera / Upload] --> B[🖼 Pillow Image Processing]

B --> C[🔤 EasyOCR Text Extraction]

C --> D[🤖 Gemini 2.5 Flash Vision]

D --> E[✅ Pydantic Schema Validation]

E --> F[⚡ Risk Engine]

F --> G[(🗄 SQLite Database)]

G --> H[📊 Dashboard]
G --> I[📁 History]
G --> J[🗺 Interactive Map]
G --> K[📄 PDF Report]

F --> L[🔊 gTTS Voice Output]
```



---

# 🚀 Technology Stack

| Layer                | Technology                |
| -------------------- | ------------------------- |
| **Frontend**         | Streamlit                 |
| **AI Vision**        | Google Gemini 2.5 Flash   |
| **OCR**              | EasyOCR                   |
| **Image Processing** | Pillow                    |
| **Data Validation**  | Pydantic                  |
| **Database**         | SQLite                    |
| **Analytics**        | Plotly                    |
| **Interactive Maps** | Folium + Streamlit Folium |
| **Voice AI**         | Google Text-to-Speech     |
| **Reports**          | ReportLab + QRCode        |
| **Version Control**  | Git & GitHub              |

---

# 📱 Application Modules

## 1. Analyze

The core intelligence module.

**Input**

* Upload image
* Live camera
* Optional location
* OCR extraction

**Output**

* Sign classification
* AI confidence
* Risk assessment
* Driver impact
* Fine possibility
* Accessibility notes
* Visual evidence
* English, Hindi & Bengali explanation
* Voice playback

---

## 2. Dashboard

Professional analytics with persistent database.

Includes:

* 📈 Total scans
* ⚠️ Warning signs
* 🎯 Average confidence
* 📅 Today's analyses
* 📊 Confidence distribution
* 📉 Daily scan trend
* 🛣️ Sign category analytics
* 🌍 Geographic statistics

---

## 3. Smart Map

Interactive Folium-based intelligence map.

Features:

* Marker clustering
* Scan locations
* Heatmap visualization
* Popup details
* City-based filtering
* Automatic coordinate storage

---

## 4. History

Persistent searchable archive.

* Search scans
* Filter by sign type
* Delete records
* JSON export
* Timestamped history
* Thumbnail storage

---

# ⚠️ Risk Intelligence Engine

Unlike ordinary AI demos, Signova AI calculates operational risk.

| Metric               | Purpose                                |
| -------------------- | -------------------------------------- |
| **AI Confidence**    | Reliability of prediction              |
| **Risk Level**       | Low · Medium · High                    |
| **Driver Impact**    | Practical effect on driving            |
| **Fine Possibility** | Possible legal consequence             |
| **Accessibility**    | Difficulty for visually impaired users |

Example:

```text
Confidence        : 98%
Risk Level        : LOW
Driver Impact     : Informational
Fine Possibility  : Possible
Accessibility     : Easy
```

---

# 🌍 Multilingual Accessibility

Every detected sign is translated into three languages.

| Language     | Output                    |
| ------------ | ------------------------- |
| 🇬🇧 English | Plain-English explanation |
| 🇮🇳 हिन्दी  | Natural Hindi translation |
| 🇧🇩 বাংলা   | Bengali translation       |

The Voice Assistant generates downloadable MP3 audio for each language.

---

# 📄 Enterprise PDF Report

Generated automatically with professional branding.

### Report contains

* Signova AI header
* Unique Report ID
* Timestamp
* Location
* Uploaded sign image
* OCR detected text
* Plain-English explanation
* Restrictions
* Recommended actions
* Risk assessment
* AI confidence
* QR verification
* Legal disclaimer

**Export format**

```text
SignovaAI_Report_YYYYMMDD_HHMMSS.pdf
```

---

# 📦 JSON Export

Machine-readable structured output.

```json
{
  "sign_type": "Parking Restriction",
  "confidence": 98,
  "detected_text": "NO PARKING 8AM–8PM",
  "risk_score": 42,
  "warning_level": "low",
  "location": "London"
}
```

Useful for future mobile or API integration.

---

# 🧩 Gemini Structured Schema

The Gemini response is validated using **Pydantic**, ensuring reliable outputs.

```json
{
  "sign_type": "...",
  "confidence": 95,
  "plain_english": "...",
  "hindi": "...",
  "bengali": "...",
  "visual_evidence": [],
  "restrictions": [],
  "recommended_actions": [],
  "risk_score": 40,
  "warning_level": "low"
}
```

---

# ⚙️ Installation

## 1. Clone Repository

```bash
git clone https://github.com/your-username/signova-ai.git
cd signova-ai
```

## 2. Create Virtual Environment

```bash
python -m venv .venv
```

**Windows**

```bash
.venv\Scripts\activate
```

**Linux / macOS**

```bash
source .venv/bin/activate
```

## 3. Install Requirements

```bash
pip install -r requirements.txt
```

---

# 🔑 Environment Configuration

Create a `.env` file:

```env
GEMINI_API_KEY=YOUR_GEMINI_API_KEY
```

A safe template is already included:

```text
.env.example
```

Never upload your real `.env` to GitHub.

---

# ▶️ Run Locally

```bash
streamlit run app.py
```

Application opens at:

```text
http://localhost:8501
```

---

# 📚 Dependencies

| Package          | Purpose            |
| ---------------- | ------------------ |
| streamlit        | User interface     |
| google-genai     | Gemini Vision API  |
| pillow           | Image processing   |
| easyocr          | OCR                |
| pydantic         | Schema validation  |
| plotly           | Interactive charts |
| folium           | Maps               |
| streamlit-folium | Map rendering      |
| reportlab        | PDF generation     |
| qrcode           | QR verification    |
| gtts             | Voice assistant    |
| python-dotenv    | Secure API loading |

---

# 🔒 Security

* ✅ API key stored in `.env`
* ✅ `.gitignore` protects secrets
* ✅ SQLite runs locally
* ✅ No hardcoded credentials
* ✅ Streamlit Cloud compatible
* ✅ Production-safe repository structure

---

# 📈 Capstone Evaluation Mapping

| Evaluation Area        | Implemented                 |
| ---------------------- | --------------------------- |
| Technical Architecture | ✅ Modular pipeline          |
| AI Integration         | ✅ Gemini + OCR Fusion       |
| Prompt Engineering     | ✅ Structured system prompts |
| UI/UX                  | ✅ Enterprise dashboard      |
| Data Visualization     | ✅ Plotly + KPIs             |
| Camera & Vision        | ✅ Native Streamlit camera   |
| Persistent Storage     | ✅ SQLite                    |
| Deployment Ready       | ✅ Streamlit Cloud           |
| GitHub Branding        | ✅ Professional README       |
| Documentation          | ✅ Architecture & workflow   |

---

# 🏆 Future Roadmap

* [ ] Real-time video sign detection
* [ ] YOLO traffic sign localization
* [ ] Offline ONNX inference
* [ ] Indian traffic sign dataset training
* [ ] Mobile application (Flutter)
* [ ] REST API for smart city integration

---
## 📚 Documentation

| Document | Description |
|----------|-------------|
| Technical Design | `project-docs/Signova_AI_Technical_Design.pdf` |
| Architecture | Mermaid diagram included in this README |

--------


# 👨‍💻 Developer

**Arijit Sen**

B.Tech AI Capstone • MirAI School of Technology • 2026

**Project:** Signova AI — Visual Intelligence for Confusing Signs

---

## 📜 License

This project was developed for the **MirAI School of Technology B.Tech AI Capstone 2026**.

Copyright © 2026 Arijit Sen · Signova AI. All rights reserved.
