📄 Product Requirements Document (PRD)

Project: Email Spam Detection System
Owner: Hussain (Team Lead)
Assistant: ChatGPT
Implementation Partner: Cursor IDE

1. Problem Statement

Email spam is a major issue that wastes time, clutters inboxes, and may lead to phishing/security threats. Current project goal: build a custom spam detection system (no external ML models allowed) trained on the Enron dataset and provide a user-friendly web interface where users can test emails and optionally analyze their Gmail inbox.

2. Current State (What We Have Now)

Dataset: Enron Email Dataset (from Kaggle).

Model: Trained custom spam/ham classifier (using TF-IDF + ML algorithm like Naive Bayes/Logistic Regression).

Development Environment: Jupyter Notebook (.ipynb).

Features:

User can manually input text inside notebook and check Spam/Ham prediction.

Model evaluation with accuracy metrics.

3. Target State (What We Want to Build)
Core Goals

Web Application (Frontend + Backend)

Web-based UI for spam detection.

User can type/paste an email → Click "Check" → Get Spam/Ham + Confidence Score.

Authentication & Gmail Integration (Optional but Advanced)

Login with Google OAuth.

Fetch last 10–20 Gmail emails of the user.

Classify emails as Spam/Ham and show dashboard with results.

Dashboard & UI/UX Features

Section 1: Manual Email Check (text input).

Section 2: Inbox Analyzer (for Gmail users).

Display classification results with color coding (Green = Ham, Red = Spam).

Show confidence scores & summary stats (e.g., % of spam in inbox).

Deployment

Host model + web app on Render / Heroku / Vercel.

Containerize with Docker for portability.

4. Functional Requirements

Model Service

Expose model as an API (/predict) → Accept email text, return prediction + confidence.

Load trained model.pkl file.

Web Frontend

Input box for manual email text.

Button: "Check Spam".

Display: result + confidence %.

Authentication (Advanced Phase)

Google login (OAuth 2.0).

Access Gmail API with user permission.

Fetch last 10–20 emails (subject + body).

Inbox Spam Analyzer

Run predictions on fetched emails.

Show results in tabular format with Spam/Ham & probability.

5. Non-Functional Requirements

Performance: Prediction < 1 sec for single email.

Scalability: Handle at least 100 requests/min (basic free-tier cloud).

Security: Store no user data; Gmail access is temporary & only with consent.

UI/UX: Minimal, clean, responsive design.

6. Tech Stack

Backend: Python (Flask or FastAPI).

Frontend: HTML/CSS/JavaScript (optionally React.js).

ML: Scikit-learn (custom TF-IDF + classifier).

Auth & APIs: Google OAuth + Gmail API.

Deployment: Render/Heroku/Vercel, Docker optional.

7. Roadmap & Phases
Phase 1 – MVP (1–2 weeks)

✅ Convert notebook → Python script → Save model (model.pkl).
✅ Build Flask/FastAPI API endpoint for predictions.
✅ Basic HTML UI (input box + predict button).

Phase 2 – Enhanced UI (2–3 weeks)

✅ Add confidence scores & color-coded results.
✅ Add dashboard design (manual input + results history).

Phase 3 – Gmail Integration (Advanced, 3–4 weeks)

✅ Add Google login.
✅ Fetch Gmail emails & classify.
✅ Show inbox analyzer dashboard.

Phase 4 – Deployment (1 week)

✅ Host app on cloud platform.
✅ Optional: Dockerize app.

8. Success Metrics

Model Performance: F1-score ≥ 0.9 on test data.

User Testing: Smooth spam detection for manual input.

Advanced Success: Gmail integration works for at least 10 test accounts.

✅ This PRD gives Cursor IDE clear guidance:

What exists (Notebook + Model).

What to build (Web UI, API, Gmail integration).

In what order (MVP → UI → Gmail → Deploy).


Project Structure:

email-spam-detector/
│
├── backend/
│   ├── app.py                 # Flask/FastAPI backend entrypoint
│   ├── model.pkl              # Trained spam detection model
│   ├── vectorizer.pkl         # TF-IDF vectorizer
│   ├── requirements.txt       # Python dependencies
│   ├── utils/
│   │   └── preprocess.py      # Email preprocessing functions
│   └── services/
│       └── predict.py         # Code to load model + run predictions
│
├── frontend/
│   ├── index.html             # Main UI page
│   ├── style.css              # Styling
│   └── script.js              # Frontend logic (fetch API calls)
│
├── data/
│   └── enron_dataset.csv      # Dataset (optional for reference)
│
├── notebooks/
│   └── email_spam_detection.ipynb  # Original notebook
│
├── deployment/
│   ├── Dockerfile             # Optional dockerization
│   └── Procfile               # For Heroku deployment
│
└── README.md                  # Project documentation

