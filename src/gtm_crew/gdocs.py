"""Export the GTM strategy document to Google Docs, with a PDF copy, and validate the result.

The markdown is uploaded to Google Drive and converted to a Google Doc, so headings,
lists and tables become real Docs formatting (a stable template: the same markdown
structure always produces the same layout). The Doc is then exported as PDF and as
plain text; the text is checked for the required sections and evidence IDs
(post-write validation against formatting drift).

One-time setup (see README): create an OAuth client of type "Desktop app" in Google
Cloud, enable the Google Drive API, save the client JSON as
credentials/google_oauth_client.json, then sign in once:

    python -m gtm_crew.gdocs --auth

Export an existing run (no LLM calls):

    python -m gtm_crew.gdocs output/<run_id>
"""

from __future__ import annotations

import json
import logging
import os
import re
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

load_dotenv()
log = logging.getLogger("gtm.gdocs")

# drive.file: the app can only see and change files it created itself.
SCOPES = ["https://www.googleapis.com/auth/drive.file"]
CLIENT_FILE = Path(os.getenv("GOOGLE_OAUTH_CLIENT_FILE", "credentials/google_oauth_client.json"))
TOKEN_FILE = Path(os.getenv("GOOGLE_TOKEN_FILE", "credentials/google_token.json"))
FOLDER_ID = os.getenv("GOOGLE_DRIVE_FOLDER_ID", "")  # optional: put the Docs in this Drive folder
DRIVE = "https://www.googleapis.com/drive/v3/files"
UPLOAD = "https://www.googleapis.com/upload/drive/v3/files"

REQUIRED_SECTIONS = ["executive summary", "competitor", "pricing", "swot", "gtm plan",
                     "quality check", "references"]


def is_configured() -> bool:
    """True when a Google sign-in exists, so the Flow can export without opening a browser."""
    return TOKEN_FILE.exists() and os.getenv("GOOGLE_DOCS_EXPORT", "1") != "0"


def _credentials(interactive: bool = False):
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES) if TOKEN_FILE.exists() else None
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    elif interactive:
        from google_auth_oauthlib.flow import InstalledAppFlow
        if not CLIENT_FILE.exists():
            sys.exit(f"OAuth client file not found: {CLIENT_FILE}. Download it from Google Cloud "
                     "(APIs & Services > Credentials > OAuth client ID > Desktop app).")
        # Fixed port so a 'Web application' client (shared with n8n) works too: register
        # http://localhost:8085/ as a redirect URI. A 'Desktop app' client accepts any port.
        port = int(os.getenv("GOOGLE_OAUTH_PORT", "8085"))
        creds = InstalledAppFlow.from_client_secrets_file(str(CLIENT_FILE), SCOPES).run_local_server(port=port)
    else:
        raise RuntimeError("Not signed in to Google. Run: python -m gtm_crew.gdocs --auth")
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text(creds.to_json(), encoding="utf-8")
    return creds


def _retryable(exc: BaseException) -> bool:
    if isinstance(exc, httpx.HTTPStatusError):
        return exc.response.status_code in (429, 500, 502, 503, 504)
    return isinstance(exc, httpx.TransportError)


@retry(retry=retry_if_exception(_retryable), wait=wait_exponential(min=2, max=30),
       stop=stop_after_attempt(4), reraise=True)
def _request(method: str, url: str, token: str, **kwargs) -> httpx.Response:
    resp = httpx.request(method, url, headers={"Authorization": f"Bearer {token}", **kwargs.pop("headers", {})},
                         timeout=60, **kwargs)
    resp.raise_for_status()
    return resp


def validate(markdown: str, doc_text: str) -> dict:
    """Check the written Doc against its source markdown."""
    text = doc_text.lower()
    missing = [s for s in REQUIRED_SECTIONS if s not in text]
    src_ids = set(re.findall(r"\bE\d+\b", markdown))
    doc_ids = set(re.findall(r"\bE\d+\b", doc_text))
    lost_ids = sorted(src_ids - doc_ids, key=lambda s: int(s[1:]))
    leftover_md = len(re.findall(r"^\s*#{1,6}\s|\*\*\S", doc_text, re.MULTILINE))  # markdown that wasn't converted
    return {
        "ok": not missing and not lost_ids and leftover_md == 0,
        "missing_sections": missing,
        "evidence_ids_in_source": len(src_ids),
        "evidence_ids_lost": lost_ids,
        "unconverted_markdown_marks": leftover_md,
        "doc_chars": len(doc_text),
    }


def export_markdown(markdown: str, title: str, out_dir: str | Path) -> dict:
    """Create a Google Doc from markdown, save a PDF copy in out_dir, and validate the Doc."""
    token = _credentials().token
    metadata = {"name": title, "mimeType": "application/vnd.google-apps.document"}
    if FOLDER_ID:
        metadata["parents"] = [FOLDER_ID]

    boundary = "gtm-doc-boundary"
    body = (f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n{json.dumps(metadata)}\r\n"
            f"--{boundary}\r\nContent-Type: text/markdown; charset=UTF-8\r\n\r\n{markdown}\r\n"
            f"--{boundary}--").encode("utf-8")
    doc = _request("POST", UPLOAD, token, params={"uploadType": "multipart", "fields": "id,name,webViewLink"},
                   headers={"Content-Type": f"multipart/related; boundary={boundary}"}, content=body).json()
    log.info("google doc created: %s", doc["webViewLink"])

    export_url = f"{DRIVE}/{doc['id']}/export"
    pdf = _request("GET", export_url, token, params={"mimeType": "application/pdf"}).content
    pdf_path = Path(out_dir) / "05_gtm_strategy_document.pdf"
    pdf_path.write_bytes(pdf)

    doc_text = _request("GET", export_url, token, params={"mimeType": "text/plain"}).text
    check = validate(markdown, doc_text)
    log.log(logging.INFO if check["ok"] else logging.WARNING, "google doc validation: %s", check)

    return {"doc_id": doc["id"], "title": doc["name"], "url": doc["webViewLink"],
            "pdf_path": str(pdf_path), "validation": check}


def export_run(run_dir: str | Path) -> dict:
    """Export output/<run_id>/05_gtm_strategy_document.md and save google_doc.json next to it."""
    run_dir = Path(run_dir)
    markdown = (run_dir / "05_gtm_strategy_document.md").read_text(encoding="utf-8")
    first_line = markdown.lstrip().splitlines()[0].lstrip("# ").strip() if markdown.strip() else "GTM Strategy"
    result = export_markdown(markdown, f"{first_line} ({run_dir.name})", run_dir)
    (run_dir / "google_doc.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    return result


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    args = sys.argv[1:]
    if args == ["--auth"]:
        _credentials(interactive=True)
        print(f"Signed in. Token saved to {TOKEN_FILE}")
        return
    if len(args) != 1:
        sys.exit(__doc__)
    result = export_run(args[0])
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
