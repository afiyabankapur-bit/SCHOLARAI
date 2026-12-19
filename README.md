# SCHOLARAI — AI-Powered Unified Scholarship Discovery & Eligibility Prediction Platform

SCHOLARAI is a full-stack EdTech web platform designed for Indian students to discover Central, State, Private, NGO, Merit, Need, Minority, and International scholarships, predict multi-dimensional eligibility using hybrid AI/ML, pre-screen documents with OCR + image forensics, track applications, and consult **ScholarBot**.

---

## Project Structure

```text
Scholar_Ai/
├── backend/
│   ├── app/
│   │   ├── chatbot/          # ScholarBot (Google Gemini API + verified catalog grounding)
│   │   ├── core/             # Config, PBKDF2 hashing, JWT auth, Fernet document encryption
│   │   ├── db/               # SQLAlchemy ORM models, MySQL/SQLite connector, seed data
│   │   ├── ml/               # Random Forest + TF-IDF + criteria eligibility engine
│   │   ├── ocr_fraud/        # PDF/Image OCR + OpenCV ELA/sharpness/hash forensics
│   │   ├── routers/          # Modular FastAPI endpoints (auth, profile, admin, etc.)
│   │   ├── main.py           # FastAPI application entrypoint
│   │   └── schemas.py        # Pydantic request schemas
│   ├── .env.example          # Environment template (MySQL URL, JWT, Gemini key)
│   ├── requirements.txt      # Python dependencies
│   ├── schema.sql            # MySQL 8.0 / 9.x schema
│   └── test_e2e.py           # End-to-end API verification suite
├── frontend/
│   ├── src/
│   │   ├── components/       # LandingPage, AuthPages, StudentDashboard, AdminDashboard, ScholarBot
│   │   ├── context/          # AuthContext
│   │   ├── data/             # Indian states, categories, courses, document metadata
│   │   └── services/         # Axios API client
│   ├── index.html
│   ├── package.json
│   └── vite.config.js        # Vite proxy (/api -> http://127.0.0.1:8000)
└── README.md
```

---

## Prerequisites

- **Node.js** 18+ and **npm**
- **Python** 3.10+ (tested on Python 3.14)
- **MySQL Server** 8.0 / 9.x (optional — if MySQL is not running or credentials are not set, the backend automatically falls back to local `backend/scholarai.db` SQLite so you can run immediately)
- *(Optional)* **Tesseract OCR** binary for image OCR (`PDF` text extraction works out-of-the-box via `pypdf`)
- *(Optional)* **Google Gemini API Key** for live LLM responses in ScholarBot

---

## Setup & Run Instructions

### 1. Configure Backend Environment (Optional MySQL & Gemini)
Copy `backend/.env.example` to `backend/.env` and update your credentials:

```env
DATABASE_URL=mysql+pymysql://root:YOUR_MYSQL_PASSWORD@127.0.0.1:3306/scholarai
JWT_SECRET_KEY=replace-with-a-long-random-secret
GEMINI_API_KEY=your-google-gemini-api-key
```

If using MySQL, make sure your MySQL Windows service is running. You may also import `backend/schema.sql` in MySQL Workbench, or let FastAPI auto-create the `scholarai` database and tables on startup.

#### Password recovery

Set `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD` and `SMTP_FROM` in the backend environment
and restart the API. Use authenticated SMTP over TLS on port 465 and an approved sender
address. Keep credentials out of source control. Missing settings disable reset requests
with HTTP 503. The API never returns a code. Active users receive a single-use code
valid for 15 minutes. Each new code replaces the previous one. Delivery runs in-process
after the response, so monitor delivery failures. Rebuild the frontend before deployment.
Existing demo codes are no longer accepted.

### 2. Install Dependencies (if not already installed)
```powershell
cd backend
python -m pip install -r requirements.txt

cd ..\frontend
npm install
```

### 3. Start the Backend Server (Terminal 1)
```powershell
cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
Backend API & Swagger Docs: `http://127.0.0.1:8000/docs`

### 4. Start the Frontend Dev Server (Terminal 2)
```powershell
cd frontend
npm run dev
```
Open the app in your browser: **`http://localhost:5173`**

---

## Demo Evaluation Accounts

Normal startup skips demo accounts and reserves the two addresses below. Existing
demo rows are preserved but cannot sign in, recover passwords or use old sessions.
Provision a separate administrator with a different address before switching over.

For local evaluation only, use separate PowerShell terminals from the repository root.

```powershell
# Terminal 1
cd backend
$env:SCHOLARAI_MODE = "demo"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# Terminal 2
cd frontend
$env:VITE_DEMO_MODE = "true"
npm run dev
```

Use one backend process. Each demo restart creates a fresh temporary SQLite database,
upload directory and keys. SMTP and Gemini are disabled. Never enter real data.
Close both terminals to clear these session settings. Production frontend builds
always omit demo sign-in controls. The smoke test selects demo mode in its own process.


- **Student Account:** `ananya.student@scholarai.in` / `Student@123`
- **Admin Account:** `admin@scholarai.in` / `Admin@123`

*(Quick demo sign-in buttons are also available on the Login page.)*

---

## Running Verification Tests

```powershell
# Backend end-to-end API suite
cd backend
python -m unittest test_demo_auth test_password_recovery
python test_e2e.py

# Frontend production build check
cd ../frontend
npm run build
```
