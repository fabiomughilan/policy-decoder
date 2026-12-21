"""Web app: serves the designed pages and a small JSON API around the Policy Decoder pipeline."""
import hmac, json, os, tempfile, time
from collections import defaultdict, deque
from dataclasses import asdict
from pathlib import Path
from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from ..compare import compare
from ..graph import decode
from ..llm import FakeLLM, AnthropicLLM, load_env
from ..ontology import load_fields
from .. import eval as ev

ROOT = Path(__file__).resolve().parents[3]
PAGES = Path(__file__).parent / "pages"
SAMPLES = {"a": ROOT / "data/samples/sample_health_policy.txt", "b": ROOT / "data/samples/sample_health_policy_b.txt"}
FAKES = {"a": ROOT / "tests/golden/sample_health.fake.json", "b": ROOT / "tests/golden/sample_health_b.fake.json"}
MAX_BYTES = 20 * 1024 * 1024
MAX_CHARS = 150_000  # refuse (not silently truncate) policies too long for one prompt
ALLOWED = {".pdf", ".txt"}

load_env()
app = FastAPI(title="Policy Decoder")

# --- Access control for endpoints that spend model credits -------------------------------------------------
# APP_PASSWORD set  -> live endpoints need header X-App-Password. Unset: open locally, but disabled on Vercel.
# Limits are in memory per server instance (best effort on serverless; also set a spend cap at the provider).
_hits: dict[str, deque] = defaultdict(deque)


def _limited(bucket: str, limit: int, window: float) -> bool:
    now, q = time.time(), _hits[bucket]
    while q and now - q[0] > window:
        q.popleft()
    if len(q) >= limit:
        return True
    q.append(now)
    return False


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    return fwd.split(",")[0].strip() or (request.client.host if request.client else "unknown")


def guard(weight_limit_env: str = "RATE_PER_HOUR", default: int = 10):
    def dep(request: Request):
        pw = os.environ.get("APP_PASSWORD")
        ip = _client_ip(request)
        if not pw:
            if os.environ.get("VERCEL"):
                raise HTTPException(503, "Live decoding is turned off on this deployment (no password configured). Use the sample buttons.")
        else:
            if len([t for t in _hits["bad:" + ip] if time.time() - t < 900]) >= 8:
                raise HTTPException(429, "Too many wrong passwords. Try again in 15 minutes.")
            if not hmac.compare_digest(request.headers.get("x-app-password", "").encode(), pw.encode()):
                _hits["bad:" + ip].append(time.time())
                raise HTTPException(401, "Password required.")
        if _limited("use:" + ip, int(os.environ.get(weight_limit_env, default)), 3600):
            raise HTTPException(429, "Hourly limit reached. Please try again later.")
    return Depends(dep)
app.mount("/static", StaticFiles(directory=Path(__file__).parent / "static"), name="static")


def nav(active: str) -> str:
    def link(key, href, text):
        cls = "text-primary font-medium text-sm" if key == active else "text-muted hover:text-ink font-medium text-sm transition-colors"
        return f'<a href="{href}" class="{cls}">{text}</a>'
    return f"""<div class="bg-neutral-bg text-neutral-text text-xs font-medium py-2 px-6 text-center tracking-wide uppercase">Educational, not insurance advice.</div>
<header class="bg-surface border-b border-border px-6 py-4 flex items-center justify-between sticky top-0 z-40">
  <div class="flex items-center gap-8">
    <a href="/" class="text-ink font-semibold text-xl flex items-center gap-2"><iconify-icon icon="lucide:file-search" class="text-primary text-2xl"></iconify-icon>Policy Decoder</a>
    <nav class="hidden md:flex items-center gap-6">{link('decode', '/decode', 'Decode')}{link('compare', '/compare', 'Compare')}{link('dashboard', '/dashboard', 'Dashboard')}</nav>
  </div>
  <a href="https://github.com/fabiomughilan/policy-decoder" class="text-muted hover:text-ink"><iconify-icon icon="lucide:github" class="text-xl"></iconify-icon></a>
</header>"""


HEAD = """<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<script src="https://cdn.tailwindcss.com"></script>
<script src="https://code.iconify.design/iconify-icon/1.0.7/iconify-icon.min.js"></script>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<script>window.authFetch=async(u,o={})=>{const h=new Headers(o.headers||{});const pw=sessionStorage.getItem('pd_pw');if(pw)h.set('X-App-Password',pw);let r=await fetch(u,{...o,headers:h});if(r.status===401){const p=prompt('This action uses paid AI credits. Enter the access password:');if(p){sessionStorage.setItem('pd_pw',p);h.set('X-App-Password',p);r=await fetch(u,{...o,headers:h});}}return r;}</script>
<script>tailwind.config={theme:{extend:{fontFamily:{sans:['Inter','sans-serif']},colors:{bg:'#F6F8FB',surface:'#FFFFFF',border:'#E3E8EF',ink:'#0E1F3A',muted:'#5B6B82',primary:{DEFAULT:'#1F5EFF',hover:'#1849CC',tint:'#EAF0FF'},verified:{text:'#0F7A55',bg:'#E6F5EE'},unverified:{text:'#A15C07',bg:'#FDF1DC'},different:{text:'#1F5EFF',bg:'#EAF0FF'},neutral:{text:'#5B6B82',bg:'#EEF1F5'},error:'#C2362B'},boxShadow:{card:'0 1px 2px rgba(14,31,58,0.06), 0 4px 16px rgba(14,31,58,0.05)'},borderRadius:{card:'14px',input:'10px',badge:'999px'}}}}</script>
<link rel="stylesheet" href="/static/theme.css"><script src="/static/motion.js" defer></script>
<style>body{font-family:'Inter',sans-serif;background:#F6F8FB;color:#0E1F3A}.tabular-nums{font-variant-numeric:tabular-nums}:focus-visible{outline:2px solid #1F5EFF;outline-offset:2px}</style>"""


def page(name: str, active: str) -> HTMLResponse:
    html = (PAGES / name).read_text(encoding="utf-8")
    return HTMLResponse(html.replace("{{HEAD}}", HEAD).replace("{{HEADER}}", nav(active)))


@app.get("/", response_class=HTMLResponse)
def landing():
    return HTMLResponse((PAGES / "landing.html").read_text(encoding="utf-8"))


@app.get("/decode", response_class=HTMLResponse)
def decode_page():
    return page("decode.html", "decode")


@app.get("/compare", response_class=HTMLResponse)
def compare_page():
    return page("compare.html", "compare")


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard_page():
    return page("dashboard.html", "dashboard")


def model_name() -> str:
    return os.environ.get("LLM_MODEL", "claude-opus-5-5")


def make_llm(key: str | None = None):
    """Demo mode (sample policies) replays recorded answers: no API key, no cost."""
    if key:
        return FakeLLM(json.loads(FAKES[key].read_text(encoding="utf-8")))
    if not (os.environ.get("LLM_API_KEY") or os.environ.get("ANTHROPIC_API_KEY")):
        raise HTTPException(503, "The AI model is not configured on this server (no API key).")
    try:
        return AnthropicLLM()
    except Exception:
        raise HTTPException(503, "The AI model is not configured correctly on this server.")


async def save_upload(up: UploadFile) -> Path:
    suffix = Path(up.filename or "").suffix.lower()
    if suffix not in ALLOWED:
        raise HTTPException(415, "Please upload a .pdf (or .txt) file.")
    data = await up.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "File is larger than 20 MB.")
    fd, name = tempfile.mkstemp(suffix=suffix)
    with os.fdopen(fd, "wb") as f:
        f.write(data)
    return Path(name)


def run_decode(path: Path, llm):
    from ..ingest import load_pages
    pages = load_pages(path)
    text_len = sum(len(p.text) for p in pages)
    if text_len < 50:
        raise HTTPException(422, "No readable text found. Scanned PDFs are not supported yet.")
    if text_len > MAX_CHARS:
        raise HTTPException(413, "This document is too long to decode in one pass. Try a shorter policy wording.")
    try:
        return decode(str(path), llm)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(502, f"Decoding failed: {type(e).__name__}. Please try again.")


def findings_json(findings):
    desc = {f["id"]: f["description"] for f in load_fields()}
    return [{**asdict(f), "description": desc.get(f.field, "")} for f in findings]


@app.post("/api/decode")
async def api_decode(file: UploadFile = File(...), _=guard()):
    path = await save_upload(file)
    try:
        findings = run_decode(path, make_llm())
    finally:
        path.unlink(missing_ok=True)  # the design promises deletion right after decoding
    return {"name": file.filename, "findings": findings_json(findings)}


@app.get("/api/decode/sample")
def api_decode_sample():
    return {"name": "Example Health Shield Policy (sample)", "findings": findings_json(decode(str(SAMPLES["a"]), make_llm("a")))}


def rows_json(rows):
    out = []
    for r in rows:
        out.append({"field": r.field, "label": r.label, "status": r.status, "note": r.note,
                    "a": asdict(r.a), "b": asdict(r.b)})
    return out


@app.post("/api/compare")
async def api_compare(file_a: UploadFile = File(...), file_b: UploadFile = File(...), _=guard()):
    pa, pb = await save_upload(file_a), await save_upload(file_b)
    try:
        llm = make_llm()
        rows = compare(run_decode(pa, llm), run_decode(pb, llm), load_fields())
    finally:
        pa.unlink(missing_ok=True); pb.unlink(missing_ok=True)
    return {"a": file_a.filename, "b": file_b.filename, "rows": rows_json(rows)}


@app.get("/api/compare/sample")
def api_compare_sample():
    fa = decode(str(SAMPLES["a"]), make_llm("a"))
    fb = decode(str(SAMPLES["b"]), make_llm("b"))
    return {"a": "Example Health Shield", "b": "Example Family Care", "rows": rows_json(compare(fa, fb, load_fields()))}


@app.get("/api/eval")
def api_eval():
    """Offline replay of recorded answers: verifies the pipeline and grounding checks, not model accuracy."""
    return {**ev.run(ev.fake_for), "mode": "replay", "model": model_name()}


@app.post("/api/eval/live")
def api_eval_live(_=guard("RATE_LIVE_EVAL_PER_HOUR", 2)):
    """Runs the real model on the golden set. Spends API credits."""
    try:
        return {**ev.run(), "mode": "live", "model": model_name()}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(502, f"Live evaluation failed: {type(e).__name__}")


@app.exception_handler(HTTPException)
async def http_err(_, exc: HTTPException):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)
