from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List, Dict, Optional
import json
import pathlib
import base64
import re

try:
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import Flow
    from googleapiclient.discovery import build
except Exception:  # pragma: no cover - optional during scaffolding
    Credentials = None  # type: ignore
    Flow = None  # type: ignore
    build = None  # type: ignore


class GmailNotConfiguredError(RuntimeError):
    pass


@dataclass
class GmailMessage:
    subject: str
    body: str


class GmailService:
    def __init__(self) -> None:
        # Will be configured if client_secret.json exists
        self._configured = self._detect_client_secret()
        self._creds: Optional[Credentials] = None
        self._scopes = [
            "https://www.googleapis.com/auth/gmail.readonly",
            "openid",
            "https://www.googleapis.com/auth/userinfo.email",
        ]

    def status(self) -> Dict[str, object]:
        return {
            "configured": self._configured,
            "authenticated": bool(self._creds and self._creds.valid),
        }

    def get_sample_emails(self) -> List[Dict[str, str]]:
        # Mocked sample data for development
        return [
            {"subject": "You won a prize!", "body": "Claim your free reward now"},
            {"subject": "Meeting notes", "body": "Here are the notes from our meeting."},
            {"subject": "URGENT: account suspended", "body": "Click this link to restore access."},
        ]

    def _detect_client_secret(self) -> bool:
        # Look for Project/backend/client_secret.json
        here = pathlib.Path(__file__).resolve().parent.parent
        return (here / "client_secret.json").exists()

    def has_client_secret(self) -> bool:
        return self._configured

    def list_messages(self, max_count: int = 10) -> List[Dict[str, str]]:
        if not self._configured or Credentials is None or build is None:
            # Fallback to sample
            return self.get_sample_emails()
        if not self._creds or not self._creds.valid:
            # In a real web app, creds are obtained via OAuth flow; for scaffolding we skip
            raise GmailNotConfiguredError("OAuth credentials not initialized. Complete OAuth flow first.")
        service = build("gmail", "v1", credentials=self._creds)
        results = service.users().messages().list(userId="me", maxResults=max_count).execute()
        messages = results.get("messages", [])
        out: List[Dict[str, str]] = []
        def _decode_b64url(data: str) -> str:
            try:
                # Gmail returns URL-safe base64 without padding
                padded = data + "=" * (-len(data) % 4)
                return base64.urlsafe_b64decode(padded.encode("utf-8")).decode("utf-8", errors="ignore")
            except Exception:
                return ""

        def _strip_html(text: str) -> str:
            return re.sub(r"<[^>]+>", " ", text)

        for m in messages:
            msg = service.users().messages().get(userId="me", id=m["id"], format="full").execute()
            headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
            subject = headers.get("subject", "(no subject)")
            payload = msg.get("payload", {})
            body_text = ""
            # Prefer text/plain parts; fallback to text/html
            def _extract_from_payload(p) -> Optional[str]:
                data = p.get("body", {}).get("data")
                if data:
                    return _decode_b64url(data)
                return None

            if payload.get("parts"):
                plain = None
                html = None
                for part in payload["parts"]:
                    mime = part.get("mimeType", "")
                    if mime.startswith("text/plain") and plain is None:
                        plain = _extract_from_payload(part)
                    elif mime.startswith("text/html") and html is None:
                        html = _extract_from_payload(part)
                body_text = plain or (_strip_html(html or ""))
            else:
                body_text = _extract_from_payload(payload) or ""

            body_text = re.sub(r"\s+", " ", body_text).strip()
            out.append({"subject": subject, "body": body_text})
        return out

    # OAuth helpers
    def oauth_authorization_url(self, redirect_uri: str) -> str:
        if not self._configured or Flow is None:
            raise GmailNotConfiguredError("client_secret.json missing or google auth libs unavailable")
        flow = Flow.from_client_secrets_file(
            os.path.join(os.path.dirname(os.path.dirname(__file__)), "client_secret.json"), scopes=self._scopes
        )
        flow.redirect_uri = redirect_uri
        auth_url, _ = flow.authorization_url(prompt="consent", access_type="offline", include_granted_scopes="true")
        return auth_url

    def oauth_exchange_code(self, code: str, redirect_uri: str) -> None:
        if not self._configured or Flow is None:
            raise GmailNotConfiguredError("client_secret.json missing or google auth libs unavailable")
        flow = Flow.from_client_secrets_file(
            os.path.join(os.path.dirname(os.path.dirname(__file__)), "client_secret.json"), scopes=self._scopes
        )
        flow.redirect_uri = redirect_uri
        flow.fetch_token(code=code)
        self._creds = flow.credentials  # type: ignore[attr-defined]
        # Persist token
        token_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "token.json")
        with open(token_path, "w") as f:
            f.write(self._creds.to_json())

    def try_load_token(self) -> bool:
        token_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "token.json")
        if not os.path.exists(token_path) or Credentials is None:
            return False
        try:
            self._creds = Credentials.from_authorized_user_file(token_path, scopes=self._scopes)
            return True
        except Exception:
            return False

    def user_info(self) -> Dict[str, str]:
        if not self._creds or not self._creds.valid or build is None:
            return {"email": ""}
        try:
            oauth2 = build("oauth2", "v2", credentials=self._creds)
            me = oauth2.userinfo().get().execute()
            return {"email": me.get("email", "")}
        except Exception:
            return {"email": ""}

    def logout(self) -> None:
        # Remove stored token and clear in-memory creds
        token_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), "token.json")
        try:
            if os.path.exists(token_path):
                os.remove(token_path)
        finally:
            self._creds = None

    def debug_info(self) -> Dict[str, object]:
        backend_dir = os.path.dirname(os.path.dirname(__file__))
        client_path = os.path.join(backend_dir, "client_secret.json")
        token_path = os.path.join(backend_dir, "token.json")
        info: Dict[str, object] = {
            "configured": self._configured,
            "imports": {
                "Credentials": Credentials is not None,
                "Flow": Flow is not None,
                "build": build is not None,
            },
            "paths": {
                "client_secret_json_exists": os.path.exists(client_path),
                "client_secret_json_path": client_path,
                "token_json_exists": os.path.exists(token_path),
                "token_json_path": token_path,
            },
            "scopes": self._scopes,
            "has_creds_in_memory": bool(self._creds),
        }
        return info


