"""Abundant Corner traffic collector — tiny FastAPI service.

Receives pageview/heartbeat beacons from abundantcornercounselling.com and
knorthtechnologies.ca and serves a live feed for the traffic dashboards.
No cookies, no IP storage, no personal data. Each visit keeps the page,
referrer, device type and user-agent family, plus the visitor's REAL city
and coordinates — resolved server-side from the request IP via ipwho.is
(the IP itself is never stored, logged, or returned) — falling back to
the browser timezone when the lookup fails.

Endpoints:
  POST /hit   beacon: {page, referrer, ua, screen, tz, key}
  GET  /live  dashboard feed: online now, recent events, aggregates, bots
  POST /log   server-log ingestion (AI crawlers etc.): {ua, path, ts, source}
  GET  /health
  Live chat (visitor <-> Yeukai, polling, no WebSockets):
    POST /chat/send      visitor message {key, visitor_id, text, name?, email?}
    GET  /chat/status    is Yeukai online? {key}
    GET  /chat/poll      visitor reads their thread {key, visitor_id, after}
    GET  /chat/list      dashboard: conversations (device/master auth)
    GET  /chat/thread    dashboard: one conversation (device/master auth)
    POST /chat/reply     dashboard: reply {device_id, code, conversation_id, text}
    POST /chat/read      dashboard: mark read {device_id, code, conversation_id}
    POST /chat/presence  dashboard heartbeat: Yeukai is online {device_id, code}
"""
import ipaddress
import json
import os
import re
import secrets
import string
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

try:
    from pywebpush import webpush, WebPushException
    _WEBPUSH_OK = True
except Exception:
    webpush = None
    WebPushException = Exception
    _WEBPUSH_OK = False

DATA = Path(os.environ.get("AC_DATA", "/data"))
DATA.mkdir(parents=True, exist_ok=True)
EVENTS = DATA / "events.jsonl"
SITE_KEY = os.environ.get("AC_SITE_KEY", "")
READ_KEY = os.environ.get("AC_READ_KEY", "")  # private read key for GET /live; only the dashboard knows it (never in site JS)
CODES = DATA / "access_codes.json"  # per-device access codes for Yeukai's dashboard (code only Keita can give)
MAX_FAILED_ATTEMPTS = 5             # wrong-code guesses before a device is locked out
LOCKOUT_SECONDS = 15 * 60           # 15-minute lockout after too many wrong guesses

ONLINE_WINDOW = 75          # seconds since last heartbeat to count as "on the site now"
MAX_EVENTS = 20000          # keep the newest N events in the file (~months at ~100 visits/day)

RANGES = {"24h": 24 * 3600, "7d": 7 * 24 * 3600, "30d": 30 * 24 * 3600, "all": None}

# --- Web Push (Yeukai's dashboard notifications) ---------------------------
SUBS = DATA / "subscriptions.json"  # stored push subscriptions (endpoint + keys)
VAPID_PRIVATE_KEY = os.environ.get("AC_VAPID_PRIVATE_KEY", "")  # Fly secret, never in git
VAPID_SUBJECT = "mailto:info@knorthtechnologies.ca"
_PUSH_SEEN: dict = {}       # visitor key -> last-seen ts (new-visitor detection)
_LAST_PUSH_TS = 0.0
_PUSH_MIN_INTERVAL = 60.0   # at most one push a minute, however many arrive
_PUSH_SEEN_WINDOW = 300.0   # a visitor unseen for 5 minutes counts as new again

AI_PATTERNS = [
    ("GPTBot", "OpenAI"), ("ChatGPT-User", "OpenAI"), ("OAI-SearchBot", "OpenAI"),
    ("ClaudeBot", "Anthropic"), ("Claude-Web", "Anthropic"), ("anthropic-ai", "Anthropic"),
    ("Googlebot", "Google"), ("Google-Extended", "Google"), ("Bingbot", "Microsoft"),
    ("bingbot", "Microsoft"), ("PerplexityBot", "Perplexity"), ("Perplexity-User", "Perplexity"),
    ("Applebot", "Apple"), ("DuckAssistBot", "DuckDuckGo"), ("CCBot", "Common Crawl"),
    ("cohere-ai", "Cohere"), ("Meta-ExternalAgent", "Meta"), ("FacebookBot", "Meta"),
    ("Bytespider", "ByteDance"), ("YandexBot", "Yandex"), ("Sogou", "Sogou"),
]

app = FastAPI(
    title="Abundant Corner traffic collector",
    docs_url=None,      # hide the auto-generated API docs (/docs) — they
    redoc_url=None,     # listed every endpoint publicly; the private
    openapi_url=None,   # endpoints are auth-checked but the list itself
)                       # must not be public. No docs, no schema endpoint.

# ---- Limits on what strangers can send (2026-12-04): size per request, and requests per minute per address ----
_BODY_MAX = 16 * 1024
_PER_MIN = {"/request-access": 5, "/verify-code": 10, "/subscribe": 10, "/unsubscribe": 10, "/chat/send": 30, "/hit": 45, "/log": 600,
            "/live": 120, "/pending-requests": 30, "/chat/list": 120, "/chat/thread": 120, "/chat/poll": 90, "/chat/status": 90}
_PER_MIN_OTHER = 240
_hits: dict = {}                       # (address, path) -> times in the last minute. In memory only; addresses are never saved.


def _too_many(ip: str, path: str) -> bool:
    now = time.time()
    if len(_hits) > 5000:              # never let the table itself grow without end
        for k in [k for k, v in _hits.items() if not v or now - v[-1] > 60]:
            _hits.pop(k, None)
        if len(_hits) > 5000:
            _hits.clear()
    key = (ip, path if path in _PER_MIN else "*")
    q = [t for t in _hits.get(key, []) if now - t < 60]
    full = len(q) >= _PER_MIN.get(path, _PER_MIN_OTHER)
    if not full:
        q.append(now)
    _hits[key] = q
    return full


class _Limits:
    def __init__(self, inner):
        self.inner = inner

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["method"] not in ("GET", "POST"):
            return await self.inner(scope, receive, send)
        if scope["method"] == "GET" and scope["path"] not in _PER_MIN:
            return await self.inner(scope, receive, send)
        head = {k.decode().lower(): v.decode("latin-1") for k, v in scope["headers"]}
        ip = head.get("fly-client-ip") or (scope.get("client") or ("?",))[0]

        async def refuse(code, why):
            body = json.dumps({"ok": False, "error": why}).encode()
            await send({"type": "http.response.start", "status": code, "headers": [(b"content-type", b"application/json")]})
            await send({"type": "http.response.body", "body": body})

        if _too_many(ip, scope["path"]):
            return await refuse(429, "slow down")
        if scope["method"] == "GET":
            return await self.inner(scope, receive, send)
        got, more = b"", True
        while more:                    # counted as it arrives, so a missing or false length header changes nothing
            m = await receive()
            if m["type"] != "http.request":
                return
            got += m.get("body", b""); more = m.get("more_body", False)
            if len(got) > _BODY_MAX:
                return await refuse(413, "too large")
        sent = False

        async def again():
            nonlocal sent
            if not sent:
                sent = True
                return {"type": "http.request", "body": got, "more_body": False}
            return await receive()

        return await self.inner(scope, again, send)


app.add_middleware(_Limits)
app.add_middleware(
    CORSMiddleware,
    # Only the two sites (beacon, chat widget, Yeukai's dashboard at
    # abundantcornercounselling.com/dashboard/) may read responses in a
    # browser. Server-side callers (dashboard sync, email cron) are not
    # affected by CORS.
    allow_origins=[
        "https://abundantcornercounselling.com",
        "https://www.abundantcornercounselling.com",
        "https://knorthtechnologies.ca",
        "https://www.knorthtechnologies.ca",
    ],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.middleware("http")
async def _security_headers(request, call_next):
    """Security headers on every response (the app had none). The
    collector serves JSON only, so a restrictive policy is safe and
    does not affect the dashboard's fetch calls."""
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Content-Security-Policy"] = "default-src 'none'; frame-ancestors 'none'"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    return response


def _read_events():
    if not EVENTS.exists():
        return []
    out = []
    try:
        for line in EVENTS.read_text().splitlines():
            try:
                out.append(json.loads(line))
            except Exception:
                continue
    except Exception:
        return []
    return out[-MAX_EVENTS:]


def _append_event(ev: dict):
    ev["ts"] = round(time.time(), 2)
    with open(EVENTS, "a") as f:
        f.write(json.dumps(ev) + "\n")
    # trim the file to the newest MAX_EVENTS
    try:
        lines = EVENTS.read_text().splitlines()
        if len(lines) > MAX_EVENTS:
            EVENTS.write_text("\n".join(lines[-MAX_EVENTS:]) + "\n")
    except Exception:
        pass


def _device_family(ua: str) -> str:
    u = (ua or "").lower()
    if "mobile" in u or "iphone" in u or "android" in u:
        return "mobile"
    if "tablet" in u or "ipad" in u:
        return "tablet"
    return "desktop"


def _ai_match(ua: str):
    for pat, vendor in AI_PATTERNS:
        if pat.lower() in (ua or "").lower():
            return {"bot": pat, "vendor": vendor}
    return None


def _host_source(r: str) -> str:
    """Source bucket from a referrer host string (no UTM tags)."""
    if not r:
        return "direct"
    if "google." in r:
        return "google"
    if "bing." in r:
        return "bing"
    if "duckduckgo." in r:
        return "duckduckgo"
    if "yahoo." in r:
        return "yahoo"
    if "facebook.com" in r or "fb." in r:
        return "facebook"
    if "instagram.com" in r:
        return "instagram"
    if "tiktok.com" in r:
        return "tiktok"
    if "linkedin.com" in r:
        return "linkedin"
    if "youtube.com" in r or "youtu.be" in r:
        return "youtube"
    if "twitter.com" in r or "x.com" in r:
        return "x"
    if "pinterest." in r:
        return "pinterest"
    if "abundantcornercounselling.com" in r:
        return "site"
    return "other"


def _source(referrer: str, page: str, utm_source: str = "", utm_medium: str = "") -> str:
    """Where a visitor came from. UTM tags win (they say exactly which
    campaign/link brought the visitor); otherwise the referrer host is
    bucketed. Paid mediums (cpc/ppc/paid) are labelled as ads, e.g.
    'google-ads'. No referrer and no UTM tags means 'direct' — the
    visitor typed the address or used a bookmark, and no tracker can
    know more than that."""
    us = (utm_source or "").strip().lower()
    um = (utm_medium or "").strip().lower()
    r = (referrer or "").lower()
    if um in ("cpc", "ppc", "paid", "paid-search", "display", "paid-social", "social-paid"):
        base = us or _host_source(r)
        if base == "direct":
            return "ads"
        return base + "-ads"
    if us:
        return us
    return _host_source(r)


def _referrer_host(referrer: str) -> str:
    try:
        from urllib.parse import urlparse
        return (urlparse(referrer or "").netloc or "")[:120]
    except Exception:
        return ""


# --- Access codes for Yeukai's dashboard -----------------------------------
# A device requests access -> server creates a random 6-digit code (pending).
# Keita gets the code by email (via the cron polling /pending-requests) and
# gives it to Yeukai. She enters it -> device is approved permanently.
# The code is never returned by /request-access; only the master key holder
# (via /pending-requests) and Keita (via email) ever see it.

def _read_codes():
    if not CODES.exists():
        return {"devices": {}}
    try:
        return json.loads(CODES.read_text())
    except Exception:
        return {"devices": {}}


def _write_codes(store: dict):
    CODES.write_text(json.dumps(store, indent=2))


def _new_code() -> str:
    return "".join(secrets.choice(string.digits) for _ in range(6))


def _same(a, b) -> bool:
    """Constant-time match of two strings (a key or code guess can't be timed)."""
    return isinstance(a, str) and isinstance(b, str) and bool(b) and secrets.compare_digest(a.encode(), b.encode())


def _check_device(device_id, code) -> bool:
    """True for an approved (device_id, code) pair. Wrong guesses count toward the same lockout as /verify-code,
    so a 6-digit code can't be guessed through the read endpoints."""
    store = _read_codes()
    dev = store.get("devices", {}).get(device_id)
    if not dev or dev.get("status") != "approved" or dev.get("locked_until", 0) > time.time():
        return False
    if _same(code, dev.get("code")):
        return True
    dev["failed_attempts"] = dev.get("failed_attempts", 0) + 1
    if dev["failed_attempts"] >= MAX_FAILED_ATTEMPTS:
        dev["locked_until"] = int(time.time()) + LOCKOUT_SECONDS
        dev["failed_attempts"] = 0
    _write_codes(store)
    return False


def _master_ok(req: Request) -> bool:
    """True if the request carries the master READ_KEY (query or header)."""
    if not READ_KEY:
        return False
    provided = req.query_params.get("key") or req.headers.get("x-read-key")
    return _same(provided, READ_KEY)


def _device_authorized(req: Request) -> bool:
    """True if the request carries an approved (device_id, code) pair."""
    device_id = req.query_params.get("device_id") or req.headers.get("x-device-id")
    code = req.query_params.get("code") or req.headers.get("x-device-code")
    if not device_id or not code:
        return False
    return _check_device(device_id, code)


@app.post("/request-access")
async def request_access(req: Request):
    """Create (or return) a pending access request for a device.
    Body: {device_id, name}. The code is NEVER returned here."""
    body = await req.json()
    device_id = str(body.get("device_id") or "")[:100]
    name = str(body.get("name") or "")[:100]
    if not device_id:
        return {"ok": False, "error": "device_id required"}
    store = _read_codes()
    devices = store.setdefault("devices", {})
    cutoff = int(time.time()) - 7 * 24 * 3600
    for stale in [d for d, v in devices.items()
                  if v.get("status") == "pending" and v.get("created_at", 0) < cutoff]:
        devices.pop(stale, None)
    dev = devices.get(device_id)
    if dev and dev.get("status") == "approved":
        return {"ok": True, "status": "approved"}
    if dev and dev.get("status") == "pending":
        if dev.get("emailed"):
            # Code was already emailed once and she is asking again (lost it?).
            # Issue a fresh code so the cron emails the new one.
            dev["code"] = _new_code()
            dev["emailed"] = False
            # A reissued code must not clear a guess lockout.
            _write_codes(store)
        return {"ok": True, "status": "pending"}
    if sum(1 for v in devices.values() if v.get("status") == "pending") >= 50:
        return {"ok": False, "error": "too many pending requests"}
    devices[device_id] = {
        "code": _new_code(),
        "name": name,
        "status": "pending",
        "created_at": int(time.time()),
        "approved_at": None,
        "emailed": False,
        "failed_attempts": 0,
        "locked_until": 0,
    }
    _write_codes(store)
    return {"ok": True, "status": "pending"}


@app.post("/verify-code")
async def verify_code(req: Request):
    """Check a code for a device. Body: {device_id, code}.
    Locks the device for 15 minutes after 5 wrong guesses."""
    body = await req.json()
    device_id = str(body.get("device_id") or "")[:100]
    code = str(body.get("code") or "")[:20]
    if not device_id or not code:
        return {"ok": False, "error": "device_id and code required"}
    store = _read_codes()
    dev = store.get("devices", {}).get(device_id)
    if not dev:
        return {"ok": False, "error": "no request for this device"}
    now = int(time.time())
    if dev.get("locked_until", 0) > now:
        return {"ok": False, "error": "locked", "retry_after": dev["locked_until"] - now}
    if dev.get("status") == "approved" and _same(code, dev.get("code")):
        return {"ok": True, "status": "approved"}
    if not _same(code, dev.get("code")):          # approved devices count wrong guesses too
        dev["failed_attempts"] = dev.get("failed_attempts", 0) + 1
        attempts_left = MAX_FAILED_ATTEMPTS - dev["failed_attempts"]
        if dev["failed_attempts"] >= MAX_FAILED_ATTEMPTS:
            dev["locked_until"] = now + LOCKOUT_SECONDS
            dev["failed_attempts"] = 0
            attempts_left = 0
        _write_codes(store)
        return {"ok": False, "error": "wrong code", "attempts_left": attempts_left}
    dev["status"] = "approved"
    dev["approved_at"] = now
    dev["failed_attempts"] = 0
    _write_codes(store)
    return {"ok": True, "status": "approved"}


@app.get("/pending-requests")
def pending_requests(req: Request):
    """Master-key only: list pending access requests (with their codes)
    so the email cron can send them to Keita."""
    if not _master_ok(req):
        return {"ok": False, "error": "unauthorized"}
    store = _read_codes()
    pending = []
    for device_id, dev in store.get("devices", {}).items():
        if dev.get("status") == "pending":
            pending.append({
                "device_id": device_id,
                "name": dev.get("name", ""),
                "code": dev.get("code", ""),
                "created_at": dev.get("created_at", 0),
                "emailed": dev.get("emailed", False),
            })
    return {"ok": True, "pending": pending}


@app.post("/ack-request")
async def ack_request(req: Request):
    """Master-key only: mark a pending request as emailed (body: {device_id})."""
    if not _master_ok(req):
        return {"ok": False, "error": "unauthorized"}
    body = await req.json()
    device_id = str(body.get("device_id") or "")[:100]
    store = _read_codes()
    dev = store.get("devices", {}).get(device_id)
    if not dev:
        return {"ok": False, "error": "no such device"}
    dev["emailed"] = True
    _write_codes(store)
    return {"ok": True}


def _site(body: dict) -> str:
    """Which site an event belongs to. Only 'abundant' and 'knorth' are
    valid; anything else (including a missing value) is 'abundant', so
    older events and the original beacon keep working."""
    s = str(body.get("site") or "abundant")[:20].lower()
    return s if s in ("abundant", "knorth") else "abundant"


# --- Web Push subscriptions + new-visitor alerts ---------------------------
def _read_subs():
    if not SUBS.exists():
        return []
    try:
        data = json.loads(SUBS.read_text())
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _write_subs(subs: list):
    SUBS.write_text(json.dumps(subs, indent=2))


def _body_device_authorized(body: dict) -> bool:
    """True if the JSON body carries an approved (device_id, code) pair."""
    device_id = str(body.get("device_id") or "")[:100]
    code = str(body.get("code") or "")[:20]
    if not device_id or not code:
        return False
    return _check_device(device_id, code)


def _pretty_page(page: str) -> str:
    if not page or page == "/":
        return "your home page"
    s = page.strip("/").replace("-", " ").replace("_", " ")
    return "the " + s[:1].upper() + s[1:] + " page"


def _send_push_to_all(ev: dict, title: str = "", body: str = ""):
    """Send one push to every stored subscription. Runs in a background
    thread so /hit stays fast. Dead endpoints (404/410) are removed."""
    subs = _read_subs()
    if not subs or not _WEBPUSH_OK or not VAPID_PRIVATE_KEY:
        return
    payload = json.dumps({
        "title": title or "New visitor on your website",
        "body": body or ("Someone just opened " + _pretty_page(ev.get("page", "/")) + "."),
    })
    dead = []
    for s in subs:
        try:
            webpush(
                subscription_info=s,
                data=payload,
                vapid_private_key=VAPID_PRIVATE_KEY,
                vapid_claims={"sub": VAPID_SUBJECT},
            )
        except Exception as ex:
            resp = getattr(ex, "response", None)
            if resp is not None and getattr(resp, "status_code", None) in (404, 410):
                dead.append(s.get("endpoint"))
    if dead:
        _write_subs([s for s in _read_subs() if s.get("endpoint") not in dead])


def _visitor_key(ev: dict):
    """Same identity the dashboard uses for 'online now': real coords
    when known, else (page, device, timezone)."""
    if isinstance(ev.get("lat"), (int, float)) and isinstance(ev.get("lon"), (int, float)):
        return (round(ev["lat"], 1), round(ev["lon"], 1), ev.get("page"), ev.get("device"))
    return (ev.get("page"), ev.get("device"), ev.get("where"))


def _norm_page(p):
    # "/book" and "/book/" are the same page — a direct load gives the
    # trailing slash, SPA navigation does not. Without this, "Most
    # visited pages" showed Book (and Individual therapy) twice.
    p = p or "/"
    if p != "/":
        p = p.rstrip("/") or "/"
    return p


def _visitor_id(ev: dict):
    """One person, not one event: same as _visitor_key but WITHOUT the
    page, so a visitor moving between pages counts once. The browser
    string separates two people in the same city on the same device."""
    if isinstance(ev.get("lat"), (int, float)) and isinstance(ev.get("lon"), (int, float)):
        return (round(ev["lat"], 1), round(ev["lon"], 1), ev.get("device"), (ev.get("ua") or "")[:80])
    return (ev.get("where"), ev.get("device"), (ev.get("ua") or "")[:80])


def _maybe_push(ev: dict):
    """Fire a push when a genuinely NEW real visitor arrives: not seen
    in the last 5 minutes, and at most one push a minute no matter how
    many arrive at once. Bots and Book clicks never trigger it."""
    global _LAST_PUSH_TS
    if not _WEBPUSH_OK or not VAPID_PRIVATE_KEY:
        return
    now = time.time()
    k = _visitor_key(ev)
    last = _PUSH_SEEN.get(k, 0)
    _PUSH_SEEN[k] = now
    if len(_PUSH_SEEN) > 5000:  # keep the table bounded
        oldest = sorted(_PUSH_SEEN.items(), key=lambda kv: kv[1])[:1000]
        for key, _ in oldest:
            _PUSH_SEEN.pop(key, None)
    if now - last < _PUSH_SEEN_WINDOW:
        return
    if now - _LAST_PUSH_TS < _PUSH_MIN_INTERVAL:
        return
    _LAST_PUSH_TS = now
    threading.Thread(target=_send_push_to_all, args=(ev,), daemon=True).start()


@app.post("/subscribe")
async def subscribe(req: Request):
    """Store a dashboard push subscription. Body: {device_id, code,
    subscription}. Auth: approved device pair (body) or master key."""
    body = await req.json()
    if not _body_device_authorized(body) and not _master_ok(req):
        return {"ok": False, "error": "unauthorized"}
    sub = body.get("subscription") or {}
    if not isinstance(sub, dict) or not sub.get("endpoint"):
        return {"ok": False, "error": "subscription required"}
    subs = [s for s in _read_subs() if s.get("endpoint") != sub.get("endpoint")]
    subs.append({
        "endpoint": str(sub.get("endpoint"))[:500],
        "keys": sub.get("keys", {}) if isinstance(sub.get("keys"), dict) else {},
        "created_at": int(time.time()),
    })
    _write_subs(subs)
    return {"ok": True, "subscriptions": len(subs)}


@app.post("/unsubscribe")
async def unsubscribe(req: Request):
    """Remove a dashboard push subscription. Body: {device_id, code,
    subscription} — endpoint identifies it."""
    body = await req.json()
    if not _body_device_authorized(body) and not _master_ok(req):
        return {"ok": False, "error": "unauthorized"}
    sub = body.get("subscription") or {}
    endpoint = str(sub.get("endpoint") or "")[:500]
    if not endpoint:
        return {"ok": False, "error": "endpoint required"}
    subs = [s for s in _read_subs() if s.get("endpoint") != endpoint]
    _write_subs(subs)
    return {"ok": True, "subscriptions": len(subs)}


# --- Real visitor location (server-side IP geolocation) -------------------
# The beacon sends only a timezone, which is far too coarse to place a dot
# on a map (a whole province shares one timezone). So the collector looks
# up the visitor's REAL city coordinates from their IP, the way Shopify's
# live view does. The IP itself is NEVER stored, logged, or returned — it
# is used only for this one lookup, then discarded. Only the resulting
# city, region, country and coordinates are kept in the event.
# Lookup: ipwho.is (free, no key, HTTPS). 1,000 requests/day per server IP,
# so results are cached by IP — one lookup per unique visitor, ever.
_GEO_CACHE: dict = {}
_GEO_TIMEOUT = 2.0


def _client_ip(req: Request) -> str:
    """The visitor's real IP, from Fly's own Fly-Client-IP header (set by
    Fly's proxy, not the visitor). A forwarded-for chain can be spoofed by
    the client, so it is never trusted here. Validated as a real IP."""
    for cand in (req.headers.get("fly-client-ip") or "",
                 (req.client.host or "") if req.client else ""):
        cand = cand.strip()
        try:
            return str(ipaddress.ip_address(cand))
        except ValueError:
            continue
    return ""


def _geo_lookup(ip: str):
    """Return {lat, lon, city, region, country, country_code} for an IP,
    or None. Cached by IP; private/unroutable IPs return None."""
    try:
        parsed = ipaddress.ip_address((ip or "").strip())
    except ValueError:
        return None
    if not parsed.is_global:
        return None
    ip = str(parsed)
    if ip in _GEO_CACHE:
        return _GEO_CACHE[ip]
    result = None
    try:
        url = "https://ipwho.is/%s?fields=success,city,region,country,country_code,latitude,longitude" % ip
        rq = urllib.request.Request(url, headers={"User-Agent": "abundant-traffic/1.0"})
        with urllib.request.urlopen(rq, timeout=_GEO_TIMEOUT) as resp:
            d = json.loads(resp.read().decode("utf-8", "replace"))
        if d.get("success") and isinstance(d.get("latitude"), (int, float)) and isinstance(d.get("longitude"), (int, float)):
            lat = float(d["latitude"]); lon = float(d["longitude"])
            if -90 <= lat <= 90 and -180 <= lon <= 180:
                result = {
                    "lat": round(lat, 4),
                    "lon": round(lon, 4),
                    "city": str(d.get("city") or "")[:80],
                    "region": str(d.get("region") or "")[:80],
                    "country": str(d.get("country") or "")[:80],
                    "country_code": str(d.get("country_code") or "")[:10],
                }
    except Exception:
        result = None
    # Cache even a miss (None) so a bad IP does not hammer the API.
    _GEO_CACHE[ip] = result
    return result


# --- Beacon flood guard (2026-12-11) ---------------------------------------
# The site key is public by design (it ships in site JS), so anyone can
# forge beacons. On Dec 11 forged floods arrived at up to 130 events in a
# minute, alternating two pages, with rotating user-agent versions and
# rotating addresses, so per-address limits alone did not bound them.
# A real tab beacons on load, every 30 s, and on becoming visible, so a
# repeat of the same page inside 10 s carries no new information. Such
# repeats are acknowledged but not stored, per address and, for visits,
# across addresses for the identical (site, page, timezone, device)
# shape. A real visitor caught by the shared shape is counted on their
# next heartbeat 30 s later; the online window is 75 s, so presence is
# not lost. Book clicks are exempt from the shared shape so a genuine
# booking click is never dropped because someone else clicked too.
_BEACON_SEEN: dict = {}
_BEACON_DEDUPE_SECONDS = 10.0


def _beacon_duplicate(ip: str, site: str, page: str, kind: str,
                      where: str, device: str) -> bool:
    now = time.time()
    if len(_BEACON_SEEN) > 5000:
        for k in [k for k, v in _BEACON_SEEN.items()
                  if now - v > _BEACON_DEDUPE_SECONDS]:
            _BEACON_SEEN.pop(k, None)
        if len(_BEACON_SEEN) > 5000:
            _BEACON_SEEN.clear()
    keys = [("ip", ip, site, page, kind)]
    if kind != "book":
        keys.append(("shape", site, page, where, device))
    if any(now - _BEACON_SEEN.get(k, 0) < _BEACON_DEDUPE_SECONDS
           for k in keys):
        return True
    for k in keys:
        _BEACON_SEEN[k] = now
    return False


@app.post("/hit")
async def hit(req: Request):
    body = await req.json()
    if not _same(body.get("key"), SITE_KEY):
        return {"ok": False, "error": "bad key"}
    ua = str(body.get("ua") or "")[:300]
    page = str(body.get("page") or "/")[:200]
    ai = _ai_match(ua)
    # Headless browsers (automation, scrapers) set navigator.webdriver.
    # They run JS like a real visitor, so the UA list above misses them;
    # the beacon reports the flag and they count as bots, not people.
    if not ai and str(body.get("webdriver") or "") in ("1", "true"):
        ai = {"bot": "Headless", "vendor": "Headless browser"}
    kind = str(body.get("kind") or "")[:20].lower()
    utm_source = str(body.get("utm_source") or "")[:80]
    utm_medium = str(body.get("utm_medium") or "")[:80]
    utm_campaign = str(body.get("utm_campaign") or "")[:120]
    ev = {
        "kind": "book" if kind == "book" else ("bot" if ai else "visit"),
        "site": _site(body),
        "page": page,
        "source": _source(str(body.get("referrer") or ""), page, utm_source, utm_medium),
        "referrer_host": _referrer_host(str(body.get("referrer") or "")),
        "utm_source": utm_source,
        "utm_medium": utm_medium,
        "utm_campaign": utm_campaign,
        "where": str(body.get("tz") or "")[:60],
        "device": _device_family(ua),
        "ua": ua[:120],
    }
    if ai:
        ev.update(ai)
    if _beacon_duplicate(_client_ip(req), ev["site"], page, ev["kind"],
                         ev["where"], ev["device"]):
        return {"ok": True, "deduped": True}
    # Real location: geolocate the visitor's IP (city-level coordinates).
    # The IP is never stored — only the resulting city/coords are kept.
    # Falls back to the timezone in `where` when the lookup fails.
    geo = _geo_lookup(_client_ip(req))
    if geo:
        ev.update(geo)
    _append_event(ev)
    # Push alert for a genuinely new real visitor (never bots, never
    # Book clicks). Runs in a background thread; /hit stays fast.
    if ev.get("kind") == "visit":
        _maybe_push(ev)
    return {"ok": True}


@app.post("/log")
async def ingest_log(req: Request):
    """Server-log ingestion for crawlers that never run JS (AI bots etc.).
    Body: {ua, path, ts, source}. Same key check as /hit."""
    body = await req.json()
    if not _same(body.get("key"), SITE_KEY):
        return {"ok": False, "error": "bad key"}
    ua = str(body.get("ua") or "")[:300]
    ai = _ai_match(ua)
    ev = {
        "kind": "bot" if ai else "visit",
        "site": _site(body),
        "page": str(body.get("path") or "/")[:200],
        "source": str(body.get("source") or "server-log")[:60],
        "where": "",
        "device": _device_family(ua),
        "ua": ua[:120],
    }
    if ai:
        ev.update(ai)
    if _beacon_duplicate(_client_ip(req), ev["site"], ev["page"],
                         ev["kind"], ev["where"], ev["device"]):
        return {"ok": True, "deduped": True}
    _append_event(ev)
    return {"ok": True}


@app.get("/live")
def live(req: Request):
    # Auth: master read key, OR an approved (device_id, code) pair.
    # Fail closed: no configured key never means open access.
    provided = req.query_params.get("key") or req.headers.get("x-read-key")
    is_master = _same(provided, READ_KEY)
    if not is_master and not _device_authorized(req):
        return {"ok": False, "error": "unauthorized"}
    # Which site's data: device/code auth (Yeukai) always sees 'abundant';
    # the master key may ask for a site with ?site= (default 'abundant').
    site = "abundant"
    if is_master:
        s = (req.query_params.get("site") or "abundant")[:20].lower()
        site = s if s in ("abundant", "knorth") else "abundant"
    now = time.time()
    events = _read_events()
    # Only this site's events (older events have no site field: they count
    # as 'abundant').
    events = [e for e in events if e.get("site", "abundant") == site]
    # Time range: ?range=24h (default) | 7d | 30d | all. "all" is everything
    # retained in the file (MAX_EVENTS newest events).
    range_name = (req.query_params.get("range") or "24h")[:10].lower()
    window = RANGES.get(range_name, RANGES["24h"])
    if window is None:
        window_events = list(events)
    else:
        window_events = [e for e in events if now - e.get("ts", 0) < window]
    # Booking clicks are their own event kind: counted separately and
    # excluded from visit totals and page/source aggregates.
    book_events = [e for e in window_events if e.get("kind") == "book"]
    visits = [e for e in window_events if e.get("kind") != "book"]
    recent = [e for e in visits if window is None or now - e.get("ts", 0) < window][-100:]
    # For the 24h default, recent is the last 24h; for longer ranges the
    # aggregates below use the full window, while `recent` stays the
    # newest 100 for the feed/chart.
    agg_events = visits if window is None else [e for e in visits if now - e.get("ts", 0) < window]
    online = [e for e in recent if now - e.get("ts", 0) < ONLINE_WINDOW]
    # de-duplicate online so one tab counts once. When an event carries
    # real coordinates, dedupe by (lat, lon, page, device) so two visitors
    # in different cities show as two dots; otherwise fall back to the
    # old (page, device, timezone) key.
    seen, online_now = set(), []
    for e in reversed(online):
        if isinstance(e.get("lat"), (int, float)) and isinstance(e.get("lon"), (int, float)):
            k = (round(e["lat"], 1), round(e["lon"], 1), e.get("page"), e.get("device"))
        else:
            k = (e.get("page"), e.get("device"), e.get("where"))
        if k in seen:
            continue
        seen.add(k)
        online_now.append(e)
    by_page, by_source, by_where, by_device = {}, {}, {}, {}
    by_city = {}
    city_pts = {}
    for e in agg_events:
        by_page[_norm_page(e.get("page"))] = by_page.get(_norm_page(e.get("page")), 0) + 1
        by_source[e.get("source", "direct")] = by_source.get(e.get("source", "direct"), 0) + 1
        if e.get("where"):
            by_where[e["where"]] = by_where.get(e["where"], 0) + 1
        by_device[e.get("device", "desktop")] = by_device.get(e.get("device", "desktop"), 0) + 1
        # Top locations by REAL city when known, else by timezone.
        if e.get("city"):
            ck = e["city"] + (", " + e["country"] if e.get("country") else "")
            by_city[ck] = by_city.get(ck, 0) + 1
        elif e.get("where"):
            by_city[e["where"]] = by_city.get(e["where"], 0) + 1
        # One mappable point per city, so the dashboard map can show the
        # places that visited in this period, not just the live ones.
        if (e.get("city") or e.get("where")) and isinstance(e.get("lat"), (int, float)) and isinstance(e.get("lon"), (int, float)):
            ck2 = (e["city"] + (", " + e["country"] if e.get("country") else "")) if e.get("city") else e["where"]
            if ck2 not in city_pts:
                city_pts[ck2] = {"city": ck2, "lat": e["lat"], "lon": e["lon"]}
    bots = [e for e in agg_events if e.get("kind") == "bot"]
    # Unique people, not raw events: one tab left open heartbeats every
    # 30 s, so the event count is not a visitor count. Bots excluded from
    # the headline figure; the device split is per person, not per event.
    real_visits = [e for e in agg_events if e.get("kind") != "bot"]
    visitors = len({_visitor_id(e) for e in real_visits})
    visitors_all = len({_visitor_id(e) for e in agg_events})
    dev_sets = {}
    for e in real_visits:
        dev_sets.setdefault(e.get("device", "desktop"), set()).add(_visitor_id(e))
    by_device_visitors = {d: len(s) for d, s in dev_sets.items()}
    # When people visit: each real visitor counted ONCE, at the time
    # they first arrived in this window. A heartbeat every 30 s would
    # otherwise let one long-open tab dominate the hour chart. Hours
    # and weekdays are in the practice's local time — Saskatchewan is
    # UTC-6 year-round (no daylight saving), so the fixed offset is
    # exact even if the container has no tz database.
    def _local_parts(ts):
        try:
            from zoneinfo import ZoneInfo
            dt = datetime.fromtimestamp(ts, tz=ZoneInfo("America/Regina"))
        except Exception:
            dt = datetime.fromtimestamp(ts - 6 * 3600, tz=timezone.utc)
        return dt.hour, dt.weekday()  # weekday: Mon=0 .. Sun=6
    first_seen = {}
    for e in real_visits:
        k = _visitor_id(e)
        ts = e.get("ts", 0)
        if k not in first_seen or ts < first_seen[k]:
            first_seen[k] = ts
    by_hour = [0] * 24
    by_dow = [0] * 7
    for ts in first_seen.values():
        hr, wd = _local_parts(ts)
        by_hour[hr] += 1
        by_dow[wd] += 1
    # Booking funnel over the same window: Book-button clicks (kind=book)
    # plus views of the /book page itself.
    book_clicks = len(book_events)
    book_page_views = sum(1 for e in agg_events if _norm_page(e.get("page")) == "/book")
    # Chart buckets, computed server-side so long ranges are not capped
    # by the 100-event feed: hourly for 24h, daily otherwise.
    if range_name == "24h":
        n_buckets, bucket_secs = 24, 3600
    elif range_name == "7d":
        n_buckets, bucket_secs = 7, 24 * 3600
    elif range_name == "30d":
        n_buckets, bucket_secs = 30, 24 * 3600
    else:
        span_days = 1
        if agg_events:
            oldest = min(e.get("ts", now) for e in agg_events)
            span_days = max(1, min(60, int((now - oldest) / (24 * 3600)) + 1))
        n_buckets, bucket_secs = span_days, 24 * 3600
    buckets = [0] * n_buckets
    for e in agg_events:
        idx = n_buckets - 1 - int((now - e.get("ts", now)) / bucket_secs)
        if 0 <= idx < n_buckets:
            buckets[idx] += 1
    return {
        "now": int(now),
        "range": range_name,
        "online_now": len(online_now),
        "online": online_now[:20],
        "recent": list(reversed(recent))[:100],
        "total": len(agg_events),
        "total_24h": len(agg_events),
        "visitors": visitors,
        "visitors_all": visitors_all,
        "by_device_visitors": by_device_visitors,
        "by_hour": by_hour,
        "by_dow": by_dow,
        "by_page": by_page,
        "by_source": by_source,
        "by_where": by_where,
        "by_city": by_city,
        "city_points": list(city_pts.values())[:50],
        "by_device": by_device,
        "bots_24h": len(bots),
        "bots_total": len(bots),
        "bots": list(reversed(bots))[:50],
        "book_clicks": book_clicks,
        "book_page_views": book_page_views,
        "buckets": buckets,
        "bucket": "hour" if range_name == "24h" else "day",
        "retained_from": int(min((e.get("ts", now) for e in events), default=now)),
    }


# --- Live chat (visitor <-> Yeukai) ---------------------------------------
# Conversations live in /data/chats.json, keyed by a random visitor id the
# site generates (localStorage) — no accounts, no IPs stored. Only the
# message text, a timestamp, and (for away messages) the name/email the
# visitor chose to leave are kept. Each conversation also carries the
# visitor's city (same IP lookup the traffic beacon uses; the IP itself
# is never stored) and a short random ref number, so the dashboard can
# name the thread by city, e.g. "Toronto Visitor 4821" — and later group
# threads by that stored city. Newest 100 conversations, 200 messages
# each. Polling only — no WebSockets.
CHATS = DATA / "chats.json"
MAX_CONVERSATIONS = 100
MAX_CHAT_MESSAGES = 200
MAX_CHAT_TEXT = 1000
_PRESENCE_TS = 0.0        # last dashboard heartbeat (Yeukai online)
_PRESENCE_WINDOW = 120.0  # online if a heartbeat arrived in the last 2 min
_LAST_CHAT_PUSH_TS = 0.0
_CHAT_SEND_TS: dict = {}  # visitor_id -> last send ts (2s rate limit)


def _read_chats():
    if not CHATS.exists():
        return {"conversations": {}}
    try:
        data = json.loads(CHATS.read_text())
        if isinstance(data, dict) and isinstance(data.get("conversations"), dict):
            return data
        return {"conversations": {}}
    except Exception:
        return {"conversations": {}}


def _write_chats(store: dict):
    CHATS.write_text(json.dumps(store))


def _chat_auth_ok(req: Request, body: dict | None = None) -> bool:
    """Dashboard auth for chat endpoints: master key, approved device pair
    (query/header or JSON body), in that order."""
    if _master_ok(req):
        return True
    if _device_authorized(req):
        return True
    if body and _body_device_authorized(body):
        return True
    return False


def _chat_push(text: str):
    """Push 'new chat message' to Yeukai's devices, at most once a minute."""
    global _LAST_CHAT_PUSH_TS
    now = time.time()
    if now - _LAST_CHAT_PUSH_TS < _PUSH_MIN_INTERVAL:
        return
    _LAST_CHAT_PUSH_TS = now
    preview = text if len(text) <= 100 else text[:100] + "…"
    threading.Thread(
        target=_send_push_to_all,
        args=({"page": "/"},),
        kwargs={"title": "New chat message on your website", "body": preview},
        daemon=True,
    ).start()


def _new_chat_ref(convs: dict) -> int:
    """Short random ID for a conversation (e.g. 4821), unique across
    stored conversations. Paired with the city, it names the thread
    (e.g. "Toronto Visitor 4821")."""
    used = {c.get("ref") for c in convs.values()}
    for _ in range(50):
        ref = secrets.randbelow(9000) + 1000
        if ref not in used:
            return ref
    return secrets.randbelow(900000) + 100000  # vanishingly unlikely fallback


# --- Automatic replies (website only, no invented answers) ------------------
# When Yeukai is offline, the collector answers a visitor's message itself,
# using ONLY facts that are actually on the website. Every answer below is
# copied from the site's own FAQ and pages (fees, booking, EMDR, crisis
# resources, speaking), so nothing here can drift into invention. Answers
# are SHORT: one or two sentences, the facts only.
# A message that matches no intent gets NO automatic reply at all — no
# fallback, no guessing. The visitor still sees the confirmation that their
# message is with Yeukai and that she will reply by email within one
# business day, and Yeukai is still notified (push + unread). Greetings
# ("hello", "hi"), hours, languages, and couples therapy are deliberately
# NOT covered: hours are not on the site, the site contradicts itself about
# languages, and couples therapy is not offered. So those get no auto
# reply, only the confirmation.
# Matching is keyword based and conservative, singular and plural alike,
# so "What service do you offer?" matches the services intent. An in-scope
# question gets its short answer every time it is asked.
# Auto messages carry from "auto" (never "yeukai"), so the dashboard and
# the site widget can label them "Automatic reply" and Yeukai can tell at
# a glance what she said herself and what the site answered.
_AUTO_INTENTS = [
    # (name, triggers, answer) — checked in order; the first match wins.
    # Crisis first, so a message that mentions both a crisis and anything
    # else always gets the crisis answer.
    ("crisis",
     ["suicide", "kill myself", "kill my self", "hurt myself", "harm myself",
      "harming myself", "hurting myself", "end my life", "want to die",
      "do not want to live", "dont want to live", "self harm", "self-harm",
      "crisis", "emergency"],
     "This is an automatic reply. I am sorry you are going through this. "
     "Abundant Corner is not a crisis service. If you are in crisis, call "
     "or text 988 in Canada right now, or call 911 in an emergency."),
    ("cancel",
     ["cancel", "reschedule", "missed my", "miss my", "change my appointment",
      "move my appointment"],
     "This is an automatic reply. Please give at least 12 hours notice to "
     "cancel or reschedule. Your first late cancellation or missed "
     "appointment is free. After that, the full session fee applies."),
    ("price",
     ["how much", "cost", "price", "fee", "fees", "charge", "affordable",
      "afford", "promo", "promotion", "discount", "rates", "rate",
      "session cost", "$50", "$120", "$180", "$260", "what does it cost"],
     "This is an automatic reply. Individual therapy is $120 for 50 "
     "minutes. Family therapy is $180 for 75 minutes. EMDR is $260 for 90 "
     "minutes. The first 15-minute consultation is free."),
    ("session_length",
     ["how long", "long is a session", "long are sessions", "duration",
      "how many minutes", "minutes long"],
     "This is an automatic reply. The free consultation is 15 minutes. "
     "Individual therapy is 50 minutes, family therapy is 75 minutes, and "
     "EMDR is 90 minutes."),
    ("book",
     ["book", "booking", "appointment", "schedule", "consultation", "sign up",
      "how do i start", "get started", "start therapy", "make an appointment",
      "available", "availability", "same day", "openings", "when can i"],
     "This is an automatic reply. You can book a free 15-minute "
     "consultation through JaneApp on the booking page. You do not need a "
     "referral."),
    ("pay",
     ["pay", "payment", "insurance", "receipt", "billing", "e-transfer",
      "etransfer", "credit card", "direct billing", "claim"],
     "This is an automatic reply. Payment is due at session time, by credit "
     "card or e-transfer through Jane. Direct billing is available: we bill "
     "your insurance provider directly. You receive a receipt after every "
     "paid session."),
    ("emdr",
     ["emdr"],
     "This is an automatic reply. EMDR is an evidence-based approach for "
     "trauma and PTSD, done by secure video. You do not have to retell "
     "every detail of what happened. How many sessions you need varies."),
    ("online",
     ["online", "virtual", "video", "in person", "in-person", "office",
      "location", "where are you", "do you have an office",
      "how does it work", "how do sessions work"],
     "This is an automatic reply. All sessions are virtual, by secure "
     "video, across Canada. There is no in-person office. You join from a "
     "private place with a camera and microphone."),
    ("services",
     ["service", "services", "offer", "offerings", "therapy", "therapies",
      "what do you offer", "what services", "what do you do", "help with",
      "help me with", "struggling with", "kinds of therapy",
      "types of therapy", "do you treat", "treat", "counselling for",
      "counseling for", "anxiety", "depression", "grief", "burnout",
      "trauma", "ptsd", "self esteem", "self-esteem", "teen", "teenager",
      "family therapy"],
     "This is an automatic reply. Abundant Corner offers individual "
     "therapy, teen and family therapy, and EMDR, for anxiety, depression, "
     "grief, burnout, trauma and PTSD, and self-esteem. The free 15-minute "
     "consultation is a good place to start."),
    ("referral",
     ["referral", "referal", "diagnosis", "diagnosed", "need a doctor"],
     "This is an automatic reply. You do not need a diagnosis or a "
     "referral from a doctor or anyone else to book."),
    ("credentials",
     ["qualified", "credentials", "registered", "license", "licence", "crpo",
      "psychologist", "qualifications", "degree", "training"],
     "This is an automatic reply. Yeukai is a Registered Psychotherapist "
     "(Qualifying) with the College of Registered Psychotherapists of "
     "Ontario, registration 18718, practising under clinical supervision. "
     "She is also a Canadian Certified Counsellor."),
    ("contact",
     ["phone", "call you", "call yeukai", "email", "number", "reach you",
      "contact", "how can i reach"],
     "This is an automatic reply. You can call 780-306-1676 or email "
     "info@abundantcornercounselling.com."),
    ("speaking",
     ["speaking", "speaker", "workshop", "keynote", "presentation",
      "corporate", "give a talk", "talk for", "speak at", "speak for",
      "speaking engagement"],
     "This is an automatic reply. Yeukai speaks for workplaces and "
     "community groups. Her signature talks are Move From Survival to "
     "Thriving, Grief Has No Off Switch, and Mental Health and Faith. "
     "Fees are on request."),
]
_AUTO_PATTERNS = [
    (name, [re.compile(r"(?<!\w)" + re.escape(t) + r"(?!\w)") for t in triggers], answer)
    for name, triggers, answer in _AUTO_INTENTS
]


def _auto_reply_for(text: str) -> tuple[str, str] | None:
    """Match a visitor message against the website-only answers.
    Returns (answer, kind) or None when nothing on the site covers it.
    Matching is whole-word, case-insensitive, so 'book' never fires on
    'facebook' and 'talk' never fires on 'I want to talk'. Couples and
    marriage work is explicitly NOT covered (the site does not offer it),
    so a message about it gets no answer even though it mentions
    'therapy' or 'offer'."""
    msg = re.sub(r"\s+", " ", (text or "").lower()).strip()
    if not msg:
        return None
    if re.search(r"(?<!\w)(couples?|marriage|marital)(?!\w)", msg):
        return None
    for name, patterns, answer in _AUTO_PATTERNS:
        if any(p.search(msg) for p in patterns):
            return (answer, "answer")
    return None


def _maybe_auto_reply(conv: dict, text: str) -> bool:
    """Append an automatic reply to a conversation, only while Yeukai is
    offline (no dashboard heartbeat in the presence window). While she is
    online she answers herself, so nothing is appended. The visitor's own
    message already notified her (push + unread), so the auto-reply itself
    sends no push and adds no unread. Returns True when one was appended.
    Only fires when the message matches a website answer. Anything else
    (greetings, hours, languages, couples therapy) gets NO automatic reply:
    the visitor sees the confirmation that their message is with Yeukai
    instead, and Yeukai answers herself."""
    if time.time() - _PRESENCE_TS < _PRESENCE_WINDOW:
        return False
    found = _auto_reply_for(text)
    if not found:
        return False
    answer, kind = found
    conv["messages"].append(
        {"ts": time.time(), "from": "auto", "text": answer, "kind": kind})
    return True


@app.post("/chat/send")
async def chat_send(req: Request):
    """Visitor sends a message (live chat or away message). Body:
    {key, visitor_id, text, name?, email?}. Name/email only come from the
    away form, so Yeukai can reply by email later."""
    body = await req.json()
    if not _same(body.get("key"), SITE_KEY):
        return {"ok": False, "error": "bad key"}
    visitor_id = str(body.get("visitor_id") or "")[:100]
    text = str(body.get("text") or "").strip()[:MAX_CHAT_TEXT]
    if not visitor_id or not text:
        return {"ok": False, "error": "visitor_id and text required"}
    now = time.time()
    if now - _CHAT_SEND_TS.get(visitor_id, 0) < 2:
        return {"ok": False, "error": "slow down"}
    _CHAT_SEND_TS[visitor_id] = now
    store = _read_chats()
    convs = store["conversations"]
    conv = convs.get(visitor_id)
    if not conv:
        conv = {"id": visitor_id, "created": now, "last_ts": now,
                "name": "", "email": "", "city": "", "country": "", "ref": 0,
                "messages": [], "unread": 0}
        convs[visitor_id] = conv
    if not conv.get("ref"):
        conv["ref"] = _new_chat_ref(convs)
    if not conv.get("city"):
        # Same city lookup the traffic beacon uses: the visitor's IP is
        # geolocated once (never stored) and only the city is kept, so
        # the thread can be named by where the visitor is from.
        geo = _geo_lookup(_client_ip(req))
        if geo and geo.get("city"):
            conv["city"] = geo["city"]
            conv["country"] = geo.get("country", "")
    if body.get("name"):
        conv["name"] = str(body.get("name"))[:100]
    if body.get("email"):
        conv["email"] = str(body.get("email"))[:200]
    conv["messages"].append({"ts": now, "from": "visitor", "text": text})
    # Automatic reply, website only: fires only while Yeukai is offline, so
    # a visitor messaging when she is away still gets an answer from the
    # site's own content instead of silence. Never while she is online.
    _maybe_auto_reply(conv, text)
    conv["messages"] = conv["messages"][-MAX_CHAT_MESSAGES:]
    conv["last_ts"] = now
    conv["unread"] = conv.get("unread", 0) + 1
    if len(convs) > MAX_CONVERSATIONS:
        for cid in sorted(convs, key=lambda c: convs[c].get("last_ts", 0))[:len(convs) - MAX_CONVERSATIONS]:
            convs.pop(cid, None)
    _write_chats(store)
    _chat_push(text)
    return {"ok": True, "conversation_id": visitor_id}


@app.get("/chat/status")
async def chat_status(req: Request):
    """Is Yeukai online right now? Public; same site key as the beacon."""
    if not _same(req.query_params.get("key") or "", SITE_KEY):
        return {"ok": False, "error": "bad key"}
    return {"ok": True, "online": time.time() - _PRESENCE_TS < _PRESENCE_WINDOW}


@app.get("/chat/poll")
async def chat_poll(req: Request):
    """Visitor reads their own thread: messages after `after` (unix ts)."""
    if not _same(req.query_params.get("key") or "", SITE_KEY):
        return {"ok": False, "error": "bad key"}
    visitor_id = (req.query_params.get("visitor_id") or "")[:100]
    try:
        after = float(req.query_params.get("after") or 0)
    except ValueError:
        after = 0
    conv = _read_chats()["conversations"].get(visitor_id)
    msgs = [m for m in (conv or {}).get("messages", []) if m.get("ts", 0) > after]
    return {"ok": True,
            "online": time.time() - _PRESENCE_TS < _PRESENCE_WINDOW,
            "messages": msgs[-100:]}


@app.get("/chat/list")
async def chat_list(req: Request):
    """Dashboard: conversations, newest first, with unread counts."""
    if not _chat_auth_ok(req):
        return {"ok": False, "error": "unauthorized"}
    convs = _read_chats()["conversations"]
    out = []
    changed = False
    for c in sorted(convs.values(), key=lambda c: c.get("last_ts", 0), reverse=True):
        if not c.get("ref"):
            # Backfill for conversations created before refs existed.
            c["ref"] = _new_chat_ref(convs)
            changed = True
        msgs = c.get("messages", [])
        out.append({"id": c["id"], "name": c.get("name", ""), "email": c.get("email", ""),
                    "city": c.get("city", ""), "country": c.get("country", ""), "ref": c.get("ref", 0),
                    "last_text": msgs[-1]["text"] if msgs else "",
                    "last_from": msgs[-1]["from"] if msgs else "",
                    "last_ts": c.get("last_ts", 0),
                    "unread": c.get("unread", 0), "count": len(msgs)})
    if changed:
        _write_chats({"conversations": convs})
    return {"ok": True, "conversations": out,
            "online": time.time() - _PRESENCE_TS < _PRESENCE_WINDOW}


@app.get("/chat/thread")
async def chat_thread(req: Request):
    """Dashboard: one full conversation."""
    if not _chat_auth_ok(req):
        return {"ok": False, "error": "unauthorized"}
    cid = (req.query_params.get("conversation_id") or "")[:100]
    conv = _read_chats()["conversations"].get(cid)
    if not conv:
        return {"ok": False, "error": "not found"}
    return {"ok": True, "conversation": {
        "id": conv["id"], "name": conv.get("name", ""), "email": conv.get("email", ""),
        "city": conv.get("city", ""), "country": conv.get("country", ""), "ref": conv.get("ref", 0),
        "created": conv.get("created", 0), "messages": conv.get("messages", [])[-MAX_CHAT_MESSAGES:]}}


@app.post("/chat/reply")
async def chat_reply(req: Request):
    """Dashboard: Yeukai replies in a conversation."""
    body = await req.json()
    if not _chat_auth_ok(req, body):
        return {"ok": False, "error": "unauthorized"}
    cid = str(body.get("conversation_id") or "")[:100]
    text = str(body.get("text") or "").strip()[:MAX_CHAT_TEXT]
    if not cid or not text:
        return {"ok": False, "error": "conversation_id and text required"}
    store = _read_chats()
    conv = store["conversations"].get(cid)
    if not conv:
        return {"ok": False, "error": "not found"}
    conv["messages"].append({"ts": time.time(), "from": "yeukai", "text": text})
    conv["messages"] = conv["messages"][-MAX_CHAT_MESSAGES:]
    conv["last_ts"] = time.time()
    conv["unread"] = 0
    _write_chats(store)
    return {"ok": True}


@app.post("/chat/read")
async def chat_read(req: Request):
    """Dashboard: mark a conversation read (clears its unread badge)."""
    body = await req.json()
    if not _chat_auth_ok(req, body):
        return {"ok": False, "error": "unauthorized"}
    cid = str(body.get("conversation_id") or "")[:100]
    store = _read_chats()
    conv = store["conversations"].get(cid)
    if conv:
        conv["unread"] = 0
        _write_chats(store)
    return {"ok": True}


@app.post("/chat/presence")
async def chat_presence(req: Request):
    """Dashboard heartbeat: called while the dashboard is open, so the
    site knows Yeukai is online for live chat. Expires after 2 minutes
    without a heartbeat (tab closed)."""
    global _PRESENCE_TS
    body = await req.json()
    if not _chat_auth_ok(req, body):
        return {"ok": False, "error": "unauthorized"}
    _PRESENCE_TS = time.time()
    return {"ok": True, "online": True}


@app.get("/health")
def health():
    return {"ok": True, "events": len(_read_events()), "subscriptions": len(_read_subs()), "push": bool(_WEBPUSH_OK and VAPID_PRIVATE_KEY)}
