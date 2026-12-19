from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import sqlite3
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api", tags=["advanced intelligence"])

# Curated starter registry. These are editorial/source-type notes, not an objective truth score.
SOURCE_REGISTRY = {
    "reuters.com": {"type": "international news agency", "signals": ["published editorial standards", "corrections policy", "named reporting"], "tier": "established"},
    "apnews.com": {"type": "international news agency", "signals": ["published standards", "corrections policy", "fact-checking desk"], "tier": "established"},
    "bbc.com": {"type": "public-service broadcaster", "signals": ["editorial guidelines", "corrections process", "named authors"], "tier": "established"},
    "bbc.co.uk": {"type": "public-service broadcaster", "signals": ["editorial guidelines", "corrections process", "named authors"], "tier": "established"},
    "dawn.com": {"type": "Pakistani newspaper", "signals": ["named reporting", "editorial ownership information", "corrections/contact channels"], "tier": "known-regional"},
    "geo.tv": {"type": "Pakistani broadcaster", "signals": ["named reporting", "editorial ownership information"], "tier": "known-regional"},
    "thenews.com.pk": {"type": "Pakistani newspaper", "signals": ["named reporting", "editorial ownership information"], "tier": "known-regional"},
    "factcheck.org": {"type": "fact-checking organisation", "signals": ["published methodology", "source citations", "corrections policy"], "tier": "fact-checker"},
    "fullfact.org": {"type": "fact-checking organisation", "signals": ["published methodology", "source citations", "corrections policy"], "tier": "fact-checker"},
    "snopes.com": {"type": "fact-checking organisation", "signals": ["published methodology", "source citations", "corrections policy"], "tier": "fact-checker"},
}

class ClaimRequest(BaseModel):
    claim: str = Field(min_length=12, max_length=1500)
    language: str = "auto"

class SearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=300)
    limit: int = Field(default=8, ge=1, le=20)

class ExplainRequest(BaseModel):
    text: str = Field(min_length=20, max_length=50000)

class LanguageRequest(BaseModel):
    text: str = Field(min_length=1, max_length=50000)

class RegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=10, max_length=128)

class LoginRequest(BaseModel):
    email: str
    password: str

class RoleUpdateRequest(BaseModel):
    role: str = Field(pattern="^(investigator|admin)$")

class AgentRequest(BaseModel):
    claim: str = Field(min_length=12, max_length=1500)


def _db_path() -> Path:
    from . import main
    return main.DB_PATH


def _conn():
    c = sqlite3.connect(_db_path())
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA foreign_keys=ON")
    return c


def init_advanced_db():
    _db_path().parent.mkdir(parents=True, exist_ok=True)
    with _conn() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users (
          id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
          salt TEXT NOT NULL, role TEXT NOT NULL DEFAULT 'investigator', created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS verification_runs (
          id TEXT PRIMARY KEY, claim TEXT NOT NULL, result_json TEXT NOT NULL, created_at TEXT NOT NULL
        );
        """)


def _now(): return datetime.now(timezone.utc).isoformat()


def _host(url: str) -> str:
    try:
        host = (urlparse(url).hostname or "").lower().strip(".")
        return host[4:] if host.startswith("www.") else host
    except Exception:
        return ""


def assess_source(url: str) -> dict:
    host = _host(url)
    if not host:
        return {"domain": None, "assessment": "unknown", "signals": [], "limitations": ["A valid absolute URL is required."]}
    match = next((v for d, v in SOURCE_REGISTRY.items() if host == d or host.endswith("." + d)), None)
    if match:
        return {"domain": host, "assessment": match["tier"], "publisher_type": match["type"], "observable_signals": match["signals"], "limitations": ["This is a starter registry, not a live audit or endorsement.", "A generally established publisher can still publish an inaccurate individual article."]}
    return {"domain": host, "assessment": "unassessed", "publisher_type": "not in local registry", "observable_signals": [], "limitations": ["No reliable assessment is available in the local registry.", "Absence from this registry does not mean a source is unreliable."]}


def search_news(query: str, limit: int = 8) -> dict:
    """Retrieve Google News RSS results. Network failures are returned explicitly."""
    url = "https://news.google.com/rss/search?" + urllib.parse.urlencode({"q": query, "hl": "en-PK", "gl": "PK", "ceid": "PK:en"})
    req = urllib.request.Request(url, headers={"User-Agent": "TruthLensAI/1.0 (research; contact: local-user)"})
    try:
        with urllib.request.urlopen(req, timeout=12) as response:
            raw = response.read(2_000_000)
        root = ET.fromstring(raw)
        items = []
        for item in root.findall("./channel/item")[:limit]:
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            pub = (item.findtext("pubDate") or "").strip()
            source_el = item.find("source")
            publisher = (source_el.text or "").strip() if source_el is not None else ""
            publisher_url = source_el.get("url", "") if source_el is not None else ""
            if title and link:
                items.append({"title": title, "url": link, "published": pub, "publisher": publisher, "publisher_url": publisher_url or None, "source_assessment": assess_source(publisher_url or link)})
        return {"status": "ok", "query": query, "items": items, "count": len(items), "provider": "Google News RSS", "notice": "Search results are leads for investigation, not proof. Open the original article and check dates, primary sources and independent corroboration."}
    except Exception as exc:
        return {"status": "unavailable", "query": query, "items": [], "count": 0, "provider": "Google News RSS", "error": type(exc).__name__, "notice": "External retrieval failed. Check internet access; no evidence has been fabricated."}


def verify_claim(claim: str) -> dict:
    retrieval = search_news(claim, 10)
    items = retrieval.get("items", [])
    # Count publisher diversity as a research aid only, never as a truth score.
    publisher_domains = sorted({_host(x.get("publisher_url") or x.get("url", "")) for x in items if _host(x.get("publisher_url") or x.get("url", ""))})
    # Do not infer truth from headlines or count results as independent corroboration.
    return {
        "claim": claim,
        "verdict": "insufficient_evidence",
        "confidence": None,
        "evidence_count": len(items),
        "distinct_publisher_domains": publisher_domains,
        "evidence": items,
        "retrieval_status": retrieval["status"],
        "method": "Search-led evidence collection; human review required",
        "reason": "Retrieved headlines are discovery leads. The system has not checked article bodies, primary documents, claim scope, dates or independent agreement, so it cannot responsibly assign true/false.",
        "next_checks": ["Open each original report.", "Find primary documents or direct statements.", "Check publication dates and geographic scope.", "Seek independent reporting not repeating the same source.", "Record evidence that contradicts the claim as well as evidence that supports it."],
    }


def _language_signals(text: str) -> dict:
    """English-only wording signals; never treats sensational language as proof."""
    terms = ["shocking", "urgent", "share immediately", "wake up", "they don't want you to know", "breaking!!!", "100% confirmed", "forward to everyone"]
    found = [term for term in terms if term.lower() in text.lower()]
    return {
        "supported_language": "English",
        "sensational_terms": found,
        "caution": "Wording signals are weak context clues, not evidence that a claim is false. English-language support only.",
    }


def explain_prediction(text: str) -> dict:
    from . import main
    prediction = main.predict_text(text)
    if not prediction:
        return {"status": "model_unavailable", "prediction": None, "explanation": [], "language_analysis": _language_signals(text), "notice": "Install a trained local model to explain a classifier prediction. Heuristic language signals are not a truth verdict."}
    explanation = []
    explanation_method = None
    try:
        import joblib
        bundle = joblib.load(main.MODEL_PATH)
        model = bundle["model"]
        # Token-level transparent approximation for the bundled TF-IDF + linear classifier.
        steps = getattr(model, "named_steps", {})
        clf = steps.get("classifier")
        try:
            from lime.lime_text import LimeTextExplainer
            if hasattr(model, "predict_proba"):
                lime_exp = LimeTextExplainer(class_names=[str(x) for x in model.classes_])
                lime_result = lime_exp.explain_instance(text, model.predict_proba, num_features=12, num_samples=800)
                explanation = [{"feature": term, "contribution": round(float(weight), 5), "direction": "toward_class" if weight >= 0 else "away_from_class"} for term, weight in lime_result.as_list()]
                explanation_method = "LIME text explainer (800 perturbation samples)"
        except ImportError:
            pass
        features = steps.get("features") or steps.get("tfidf")
        if not explanation and clf is not None and features is not None and hasattr(clf, "coef_"):
            names = features.get_feature_names_out()
            matrix = features.transform([text])
            row = matrix.tocoo()
            class_index = list(clf.classes_).index(prediction["label"]) if prediction["label"] in list(clf.classes_) else 0
            coef = clf.coef_[0] if len(clf.coef_) == 1 else clf.coef_[class_index]
            if len(clf.coef_) == 1 and class_index == 0: coef = -coef
            scored = [(str(names[i]), float(v * coef[i])) for i, v in zip(row.col, row.data)]
            explanation = [{"feature": t, "contribution": round(v, 5), "direction": "toward_predicted_class" if v >= 0 else "away_from_predicted_class"} for t, v in sorted(scored, key=lambda z: abs(z[1]), reverse=True)[:12]]
            explanation_method = "TF-IDF feature contribution approximation"
    except Exception:
        explanation = []
    return {"status": "completed" if explanation else "partial", "prediction": prediction, "explanation": explanation, "method": explanation_method or "Model-specific explainer unavailable", "language_analysis": _language_signals(text), "notice": "This is a local feature-contribution explanation, not a causal explanation. It explains the classifier's output, not whether the claim is true."}


def _secret() -> bytes:
    from . import main
    path = main.BASE_DIR / "data" / ".auth_secret"
    env = os.getenv("TRUTHLENS_AUTH_SECRET")
    if env: return env.encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists(): path.write_text(secrets.token_urlsafe(48), encoding="utf-8")
    return path.read_text(encoding="utf-8").strip().encode()


def _b64(data: bytes) -> str: return base64.urlsafe_b64encode(data).decode().rstrip("=")
def _token(user: dict) -> str:
    header = _b64(b'{"alg":"HS256","typ":"JWT"}')
    payload = _b64(json.dumps({"sub": user["id"], "email": user["email"], "role": user["role"], "exp": int(time.time()) + 60 * 60 * 12}).encode())
    msg = f"{header}.{payload}".encode()
    sig = _b64(hmac.new(_secret(), msg, hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


def _current_user(request: Request) -> dict:
    auth = request.headers.get("authorization", "")
    if not auth.startswith("Bearer "): raise HTTPException(401, "Bearer token required")
    try:
        token = auth[7:]
        h, p, s = token.split(".")
        msg = f"{h}.{p}".encode()
        expected = _b64(hmac.new(_secret(), msg, hashlib.sha256).digest())
        if not hmac.compare_digest(s, expected): raise ValueError("signature")
        data = json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)))
        if int(data["exp"]) < int(time.time()): raise ValueError("expired")
        with _conn() as c: row = c.execute("SELECT id,email,role FROM users WHERE id=?", (data["sub"],)).fetchone()
        if not row: raise ValueError("user")
        return dict(row)
    except Exception:
        raise HTTPException(401, "Invalid or expired session")


@router.post("/research/search")
def research_search(payload: SearchRequest):
    return search_news(payload.query, payload.limit)

@router.post("/verification/claim")
def claim_verification(payload: ClaimRequest):
    result = verify_claim(payload.claim)
    run_id = "VR-" + secrets.token_hex(5).upper()
    with _conn() as c: c.execute("INSERT INTO verification_runs VALUES (?,?,?,?)", (run_id, payload.claim, json.dumps(result), _now()))
    return {"verification_id": run_id, **result}

@router.get("/sources/credibility")
def source_credibility(url: str):
    return assess_source(url)

@router.post("/explain")
def explain(payload: ExplainRequest):
    return explain_prediction(payload.text)

@router.post("/language/inspect")
def language_inspect(payload: LanguageRequest):
    return _language_signals(payload.text)

@router.post("/agents/verify")
def agents_verify(payload: AgentRequest):
    # Deterministic specialist workflow. It is an orchestrated pipeline, not an LLM swarm.
    research = search_news(payload.claim, 8)
    sources = [x["source_assessment"] for x in research.get("items", [])]
    result = verify_claim(payload.claim)
    return {"orchestration": "TruthLens deterministic specialist pipeline", "agents": [
        {"name": "Claim parser", "status": "completed", "output": {"claim": payload.claim}},
        {"name": "Evidence researcher", "status": research["status"], "output": {"retrieved": research.get("count", 0), "provider": research.get("provider")}},
        {"name": "Source assessor", "status": "completed", "output": {"assessed_sources": len(sources), "registered_sources": sum(1 for s in sources if s.get("assessment") not in ("unknown", "unassessed"))}},
        {"name": "Claim reviewer", "status": "completed", "output": {"verdict": result["verdict"], "reason": result["reason"]}},
    ], "final_result": result, "notice": "This is a transparent rule-based workflow, not autonomous LLM agents. A human investigator must inspect the original evidence."}

@router.post("/forensics/{media_type}/screen")
async def media_screen(media_type: str, request: Request):
    if media_type not in {"image", "audio", "video"}: raise HTTPException(404, "Unsupported media type")
    body = bytearray()
    async for chunk in request.stream():
        body.extend(chunk)
        if len(body) > 20 * 1024 * 1024: raise HTTPException(413, "Maximum forensic upload size is 20 MB")
    if not body: raise HTTPException(400, "Upload bytes in the request body")
    digest = hashlib.sha256(body).hexdigest()
    return {"media_type": media_type, "sha256": digest, "bytes_received": len(body), "status": "detector_not_installed", "authenticity_verdict": None, "manipulation_score": None, "notice": f"Integrity hash generated. No validated {media_type} deepfake/manipulation model is installed, so authenticity is not assessed."}

@router.post("/auth/register")
def register(payload: RegisterRequest):
    email = payload.email.strip().lower()
    if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email): raise HTTPException(422, "Enter a valid email address")
    salt = secrets.token_bytes(16)
    hashed = hashlib.pbkdf2_hmac("sha256", payload.password.encode(), salt, 240000)
    uid = secrets.token_hex(12)
    role = "admin" if email in {x.strip().lower() for x in os.getenv("TRUTHLENS_ADMIN_EMAILS", "").split(",") if x.strip()} else "investigator"
    try:
        with _conn() as c: c.execute("INSERT INTO users VALUES (?,?,?,?,?,?)", (uid, email, _b64(hashed), _b64(salt), role, _now()))
    except sqlite3.IntegrityError: raise HTTPException(409, "An account with this email already exists")
    user = {"id": uid, "email": email, "role": role}
    return {"user": user, "access_token": _token(user), "token_type": "bearer", "expires_in": 43200}

@router.post("/auth/login")
def login(payload: LoginRequest):
    email = payload.email.strip().lower()
    with _conn() as c: row = c.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    if not row: raise HTTPException(401, "Email or password is incorrect")
    candidate = hashlib.pbkdf2_hmac("sha256", payload.password.encode(), base64.urlsafe_b64decode(row["salt"] + "=" * (-len(row["salt"]) % 4)), 240000)
    if not hmac.compare_digest(_b64(candidate), row["password_hash"]): raise HTTPException(401, "Email or password is incorrect")
    user = {"id": row["id"], "email": row["email"], "role": row["role"]}
    return {"user": user, "access_token": _token(user), "token_type": "bearer", "expires_in": 43200}

@router.get("/auth/me")
def auth_me(user: dict = Depends(_current_user)):
    return {"user": user}

@router.get("/auth/users")
def auth_users(user: dict = Depends(_current_user)):
    if user["role"] != "admin": raise HTTPException(403, "Administrator role required")
    with _conn() as c: rows = c.execute("SELECT id,email,role,created_at FROM users ORDER BY created_at").fetchall()
    return {"items": [dict(r) for r in rows]}

@router.get("/verification/history")
def verification_history():
    with _conn() as c: rows = c.execute("SELECT id,claim,result_json,created_at FROM verification_runs ORDER BY created_at DESC LIMIT 50").fetchall()
    return {"items": [{"id":r["id"], "claim":r["claim"], "result":json.loads(r["result_json"]), "created_at":r["created_at"]} for r in rows]}

@router.get("/reports/{investigation_id}.pdf")
def investigation_pdf(investigation_id: str):
    from . import main
    with main.db() as c:
        row = c.execute("SELECT * FROM investigations WHERE id=?", (investigation_id,)).fetchone()
    if row is None: raise HTTPException(404, "Investigation not found")
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
        from reportlab.lib.units import mm
        from io import BytesIO
        buf = BytesIO(); doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=18*mm, leftMargin=18*mm, topMargin=18*mm, bottomMargin=18*mm)
        styles = getSampleStyleSheet(); story = [Paragraph("TruthLens AI — Investigation Report", styles["Title"]), Spacer(1, 8*mm)]
        safe = lambda x: str(x or "—").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        prediction = json.loads(row["prediction_json"]) if row["prediction_json"] else None
        details = [("Case ID", row["id"]), ("Title", row["title"]), ("Input type", row["input_type"]), ("Source", row["source"]), ("Created", row["created_at"]), ("Language", row["language"]), ("Model status", row["model_status"]), ("Model output", json.dumps(prediction, ensure_ascii=False) if prediction else "No model prediction stored"), ("Content", row["original_text"] or "No extracted text")]
        for label, value in details:
            story.append(Paragraph(f"<b>{label}</b>: {safe(value)}", styles["BodyText"])); story.append(Spacer(1, 3*mm))
        story.append(Spacer(1, 5*mm)); story.append(Paragraph("Methodology note: A classifier label is not independent fact verification. Media extraction is not deepfake detection. This report contains only records stored for this investigation.", styles["Italic"]))
        doc.build(story)
        return Response(buf.getvalue(), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="TruthLens-{investigation_id}.pdf"'})
    except ImportError: raise HTTPException(503, "Install reportlab to enable PDF report generation")

@router.post("/research/papers")
def research_papers(payload: SearchRequest):
    url = "https://api.crossref.org/works?" + urllib.parse.urlencode({"query.bibliographic": payload.query, "rows": payload.limit, "select": "title,author,published,DOI,URL,publisher,type"})
    req = urllib.request.Request(url, headers={"User-Agent": "TruthLensAI/1.0 (local research tool)"})
    try:
        with urllib.request.urlopen(req, timeout=12) as response: data = json.loads(response.read(2_000_000))
        items=[]
        for work in data.get("message",{}).get("items",[]):
            title=(work.get("title") or [""])[0]
            if not title: continue
            authors=[]
            for a in work.get("author",[])[:5]:
                authors.append(" ".join(x for x in [a.get("given"),a.get("family")] if x))
            date_parts=(work.get("published") or work.get("published-print") or {}).get("date-parts",[[None]])[0]
            items.append({"title":title,"authors":authors,"year":date_parts[0] if date_parts else None,"doi":work.get("DOI"),"url":work.get("URL"),"publisher":work.get("publisher"),"type":work.get("type")})
        return {"status":"ok","query":payload.query,"provider":"Crossref REST API","items":items,"count":len(items),"notice":"Metadata discovery only. Read the paper, inspect its methods, publication status and limitations before treating it as evidence."}
    except Exception as exc:
        return {"status":"unavailable","query":payload.query,"provider":"Crossref REST API","items":[],"count":0,"error":type(exc).__name__,"notice":"Research-paper retrieval failed; no results were fabricated."}

@router.get("/model/comparison")
def model_comparison():
    from . import main
    path=main.MODEL_PATH.parent / "model_comparison.json"
    if not path.exists(): return {"status":"not_run","comparison":None,"notice":"Run benchmark_models.py with a reviewed labelled CSV to generate a shared-split comparison."}
    try: return {"status":"available","comparison":json.loads(path.read_text(encoding="utf-8"))}
    except Exception: return {"status":"error","comparison":None,"notice":"The saved comparison file could not be read."}


@router.patch("/auth/users/{user_id}/role")
def update_user_role(user_id: str, payload: RoleUpdateRequest, user: dict = Depends(_current_user)):
    if user["role"] != "admin": raise HTTPException(403, "Administrator role required")
    if user_id == user["id"] and payload.role != "admin": raise HTTPException(409, "You cannot remove your own administrator role")
    with _conn() as c:
        cur = c.execute("UPDATE users SET role=? WHERE id=?", (payload.role, user_id))
    if cur.rowcount == 0: raise HTTPException(404, "User not found")
    return {"updated": True, "user_id": user_id, "role": payload.role}
