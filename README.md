Email Spam Detection System

Structure follows `Project/prd.md`. Start the app by running the backend and opening the frontend `index.html`.

Directories:
- `backend/`: FastAPI app, model artifacts, utilities
- `frontend/`: Static HTML/CSS/JS client
- `notebooks/`: Original notebook reference
- `data/`: Optional dataset reference
- `deployment/`: Dockerfile and Procfile (optional)

Quickstart
1) Create and activate a Python 3.10+ venv
2) `pip install -r backend/requirements.txt`
3) Run: `uvicorn backend.app:app --reload`
4) Open `frontend/index.html` in a browser

Google OAuth (optional)
- Create a Google Cloud project and enable Gmail API.
- OAuth 2.0 Client IDs: type Web application. Authorized redirect URI:
  - `http://127.0.0.1:8000/auth/callback`
- Download `client_secret.json` and place it in `Project/backend/client_secret.json`.
- Restart API. Click “Login with Google” in the UI. After consent, token is saved to `Project/backend/token.json`.

Deploy to GitHub (step-by-step)
1) Initialize git in the Project folder (this folder only)
   - Ensure `.gitignore` excludes `.venv`, dataset, and tokens
2) Create a new GitHub repository (no README/license/gitignore)
3) Run these commands in PowerShell from `Project/`:

```powershell
git init
git add .
git commit -m "Initial commit: spam detector MVP"
git branch -M main
git remote add origin https://github.com/<your-username>/<your-repo>.git
git push -u origin main
```

Notes
- Do NOT commit `backend/client_secret.json`, `backend/token.json`, or datasets.
- To deploy on Render/Heroku:
  - Use `deployment/Procfile` and `backend/requirements.txt`
  - Entrypoint: `uvicorn backend.app:app --host 0.0.0.0 --port $PORT`
  - Serve static files via a separate static host or mount `/ui` as done in `backend/app.py`.




