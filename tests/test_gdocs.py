"""Unit tests for the Google Docs export (upload, PDF, post-write validation) with the Google API mocked."""

import json

import httpx
import pytest

from gtm_crew import gdocs

MARKDOWN = """# GTM Strategy - Test Product

## Executive summary
Low-cost assistant [E1].

## Competitor analysis
| Competitor | Price |
|---|---|
| Otter | $8.33 [E2] |

## Pricing matrix
See above [E2].

## SWOT
Strength: price [E1].

## GTM plan
Launch in 90 days.

## Quality check
No uncited claims.

## References
E1 https://example.com/a
E2 https://otter.ai/pricing
"""

# What Google returns when the markdown above is converted well, exported as plain text.
DOC_TEXT = MARKDOWN.replace("# ", "").replace("#", "")


class FakeGoogle:
    """Stands in for gdocs._request: records calls and returns canned Drive API responses."""

    def __init__(self, doc_text=DOC_TEXT):
        self.calls = []
        self.doc_text = doc_text

    def __call__(self, method, url, token, **kw):
        self.calls.append({"method": method, "url": url, "token": token, **kw})
        req = httpx.Request(method, url)
        if method == "POST":
            return httpx.Response(200, request=req, json={
                "id": "doc123", "name": "GTM", "webViewLink": "https://docs.google.com/document/d/doc123/edit"})
        if kw["params"]["mimeType"] == "application/pdf":
            return httpx.Response(200, request=req, content=b"%PDF-1.7 fake")
        return httpx.Response(200, request=req, text=self.doc_text)


@pytest.fixture
def google(monkeypatch):
    fake = FakeGoogle()
    monkeypatch.setattr(gdocs, "_request", fake)
    monkeypatch.setattr(gdocs, "_credentials", lambda interactive=False: type("C", (), {"token": "tok"})())
    monkeypatch.setattr(gdocs, "FOLDER_ID", "")
    return fake


# ---- post-write validation -------------------------------------------------------------

def test_validate_passes_for_a_well_converted_doc():
    check = gdocs.validate(MARKDOWN, DOC_TEXT)
    assert check["ok"] is True
    assert check["evidence_ids_in_source"] == 2


def test_validate_flags_missing_sections_and_lost_evidence_ids():
    text = DOC_TEXT.replace("Quality check", "").replace("[E2]", "")
    check = gdocs.validate(MARKDOWN, text.replace("E2 https://otter.ai/pricing", ""))
    assert check["ok"] is False
    assert check["missing_sections"] == ["quality check"]
    assert check["evidence_ids_lost"] == ["E2"]


def test_validate_flags_markdown_that_was_not_converted():
    check = gdocs.validate(MARKDOWN, MARKDOWN)          # headings still start with '#'
    assert check["ok"] is False and check["unconverted_markdown_marks"] > 0


# ---- export ------------------------------------------------------------------------------

def test_export_uploads_markdown_as_google_doc(google, tmp_path):
    result = gdocs.export_markdown(MARKDOWN, "GTM - Test", tmp_path)

    upload = google.calls[0]
    assert upload["method"] == "POST" and upload["url"] == gdocs.UPLOAD
    assert upload["params"]["uploadType"] == "multipart"
    assert upload["token"] == "tok"
    body = upload["content"].decode("utf-8")
    assert '"mimeType": "application/vnd.google-apps.document"' in body     # convert to a Google Doc
    assert "Content-Type: text/markdown" in body and "| Otter | $8.33 [E2] |" in body
    assert result["url"].endswith("/doc123/edit")


def test_export_saves_pdf_and_validates(google, tmp_path):
    result = gdocs.export_markdown(MARKDOWN, "GTM - Test", tmp_path)
    exports = [c["params"]["mimeType"] for c in google.calls[1:]]
    assert exports == ["application/pdf", "text/plain"]
    assert (tmp_path / "05_gtm_strategy_document.pdf").read_bytes() == b"%PDF-1.7 fake"
    assert result["validation"]["ok"] is True


def test_export_puts_doc_in_configured_folder(google, tmp_path, monkeypatch):
    monkeypatch.setattr(gdocs, "FOLDER_ID", "folder42")
    gdocs.export_markdown(MARKDOWN, "GTM - Test", tmp_path)
    assert '"parents": ["folder42"]' in google.calls[0]["content"].decode()


def test_export_run_writes_google_doc_json(google, tmp_path):
    (tmp_path / "05_gtm_strategy_document.md").write_text(MARKDOWN, encoding="utf-8")
    gdocs.export_run(tmp_path)
    saved = json.loads((tmp_path / "google_doc.json").read_text(encoding="utf-8"))
    assert saved["doc_id"] == "doc123" and saved["validation"]["ok"] is True
    assert google.calls[0]["content"].decode().count("GTM Strategy - Test Product") >= 1  # title from heading


def test_request_retries_google_rate_limits(monkeypatch):
    from tenacity import wait_none
    monkeypatch.setattr(gdocs._request.retry, "wait", wait_none())
    replies = [429, 503, 200]

    def fake(method, url, **kw):
        return httpx.Response(replies.pop(0), request=httpx.Request(method, url), json={})

    monkeypatch.setattr(httpx, "request", fake)
    assert gdocs._request("GET", "https://www.googleapis.com/x", "tok").status_code == 200
    assert replies == []


def test_is_configured_requires_a_saved_sign_in(tmp_path, monkeypatch):
    monkeypatch.setattr(gdocs, "TOKEN_FILE", tmp_path / "token.json")
    monkeypatch.delenv("GOOGLE_DOCS_EXPORT", raising=False)
    assert gdocs.is_configured() is False
    (tmp_path / "token.json").write_text("{}")
    assert gdocs.is_configured() is True
    monkeypatch.setenv("GOOGLE_DOCS_EXPORT", "0")
    assert gdocs.is_configured() is False
