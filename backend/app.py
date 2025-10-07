from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import os

from fastapi.staticfiles import StaticFiles
from fastapi.responses import RedirectResponse

from .services.predict import PredictionService, ModelNotLoadedError
from .services.gmail import GmailService, GmailNotConfiguredError


class PredictRequest(BaseModel):
    text: str


class PredictResponse(BaseModel):
    label: str
    confidence: float


app = FastAPI(title="Email Spam Detection API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_origin_regex=".*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


prediction_service: Optional[PredictionService] = None
gmail_service: Optional[GmailService] = None


@app.on_event("startup")
def on_startup() -> None:
    global prediction_service
    prediction_service = PredictionService()
    # Model artifacts may not exist yet until training; lazy-load is supported in service

    # Mount frontend static files at /ui/ to avoid CORS issues when testing locally
    try:
        backend_dir = os.path.dirname(__file__)
        project_dir = os.path.dirname(backend_dir)
        frontend_dir = os.path.join(project_dir, "frontend")
        if os.path.isdir(frontend_dir):
            app.mount("/ui", StaticFiles(directory=frontend_dir, html=True), name="ui")
    except Exception:
        # Non-fatal if static mount fails
        pass

    # Initialize Gmail service (will operate in mock mode if creds missing)
    global gmail_service
    gmail_service = GmailService()
    # Try load existing token
    try:
        gmail_service.try_load_token()
    except Exception:
        pass


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/predict", response_model=PredictResponse)
def predict(request: PredictRequest) -> PredictResponse:
    if not request.text or not request.text.strip():
        raise HTTPException(status_code=400, detail="text is required")

    assert prediction_service is not None
    try:
        label, confidence = prediction_service.predict(request.text)
        return PredictResponse(label=label, confidence=confidence)
    except ModelNotLoadedError as e:
        raise HTTPException(status_code=503, detail=str(e))


class PredictBatchRequest(BaseModel):
    texts: List[str]


@app.post("/predict_batch")
def predict_batch(request: PredictBatchRequest) -> List[PredictResponse]:
    if not request.texts:
        raise HTTPException(status_code=400, detail="texts is required")
    assert prediction_service is not None
    responses: List[PredictResponse] = []
    for t in request.texts:
        try:
            label, confidence = prediction_service.predict(t or "")
        except ModelNotLoadedError as e:
            raise HTTPException(status_code=503, detail=str(e))
        responses.append(PredictResponse(label=label, confidence=confidence))
    return responses


@app.get("/gmail/sample")
def gmail_sample() -> dict:
    assert gmail_service is not None
    items = gmail_service.get_sample_emails()
    return {"items": items}


@app.get("/gmail/status")
def gmail_status() -> dict:
    assert gmail_service is not None
    info = gmail_service.status()
    info.update(gmail_service.user_info())
    return info


@app.get("/gmail/inbox")
def gmail_inbox(max_count: int = 10) -> dict:
    assert gmail_service is not None
    try:
        items = gmail_service.list_messages(max_count=max_count)
        return {"items": items}
    except GmailNotConfiguredError as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.get("/auth/login")
def auth_login() -> dict:
    assert gmail_service is not None
    # For local dev: redirect URI back to FastAPI
    redirect_uri = "http://127.0.0.1:8000/auth/callback"
    try:
        url = gmail_service.oauth_authorization_url(redirect_uri)
        return {"url": url}
    except GmailNotConfiguredError as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.get("/auth/callback")
def auth_callback(code: str):
    assert gmail_service is not None
    redirect_uri = "http://127.0.0.1:8000/auth/callback"
    try:
        gmail_service.oauth_exchange_code(code, redirect_uri)
        return RedirectResponse(url="/ui/")
    except GmailNotConfiguredError as e:
        raise HTTPException(status_code=503, detail=str(e))


@app.get("/gmail/debug")
def gmail_debug() -> dict:
    assert gmail_service is not None
    return gmail_service.debug_info()


@app.post("/auth/logout")
def auth_logout() -> dict:
    assert gmail_service is not None
    gmail_service.logout()
    return {"status": "ok"}


@app.get("/gmail/analyze")
def gmail_analyze(max_count: int = 10) -> dict:
    assert gmail_service is not None and prediction_service is not None
    try:
        items = gmail_service.list_messages(max_count=max_count)
    except GmailNotConfiguredError as e:
        raise HTTPException(status_code=503, detail=str(e))
    results = []
    spam_count = 0
    for item in items:
        text = f"{item.get('subject','')}\n{item.get('body','')}".strip()
        label, confidence = prediction_service.predict(text)
        if label == "Spam":
            spam_count += 1
        results.append({
            "subject": item.get("subject", ""),
            "body": item.get("body", ""),
            "label": label,
            "confidence": confidence,
        })
    total = len(results) or 1
    spam_ratio = spam_count / total
    return {"items": results, "summary": {"total": len(results), "spam": spam_count, "spam_ratio": spam_ratio}}





