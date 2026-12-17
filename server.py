#!/usr/bin/env python3
"""
server.py - private server skeleton for Power Rangers All Stars (preservation).

What it does right now:
  * Accepts EVERY request (any method, any path) and logs it in full to
    logs/requests.jsonl. Run the client against it and you get an exact list
    of the endpoints the game expects.
  * Answers from, in order:
        1. a registered handler  (see HANDLERS below)
        2. a file in responses/  (e.g. responses/POST_api_login.json)
        3. a generic stub        {"status": "ok", "stub": true}
  * Keeps simple per-player state in state.json.

Run:
    pip install -r requirements.txt
    python server.py                # listens on 0.0.0.0:8080

Workflow:
    1. Point the client here (redirect_proxy.py, or patch the URL in the APK).
    2. Launch the game, watch the console for "UNHANDLED" lines.
    3. For each endpoint, read the decompiled client code to learn the
       expected JSON shape, then add a handler or drop a file in responses/.
"""
import json, os, re, time, threading
from flask import Flask, request, jsonify, Response

app = Flask(__name__)
BASE = os.path.dirname(os.path.abspath(__file__))
LOG_DIR = os.path.join(BASE, "logs"); os.makedirs(LOG_DIR, exist_ok=True)
RESP_DIR = os.path.join(BASE, "responses"); os.makedirs(RESP_DIR, exist_ok=True)
STATE_FILE = os.path.join(BASE, "state.json")
_lock = threading.Lock()

# ---------------------------------------------------------------- state ----
def load_state():
    try:
        with open(STATE_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"players": {}}

def save_state(s):
    with _lock, open(STATE_FILE, "w") as f:
        json.dump(s, f, indent=2)

def get_player(pid):
    s = load_state()
    p = s["players"].setdefault(pid, {
        "id": pid, "name": "Ranger", "level": 1, "xp": 0,
        "coins": 10000, "gems": 500, "energy": 30,
        "roster": [], "created": int(time.time()),
    })
    save_state(s)
    return p

# ------------------------------------------------------------- handlers ----
HANDLERS = {}

def handler(method, path):
    """Register a handler: @handler("POST", "/api/login")"""
    def deco(fn):
        HANDLERS[(method.upper(), path.rstrip("/") or "/")] = fn
        return fn
    return deco

# EXAMPLES - rename paths/fields to match what the real client sends.
@handler("GET", "/health")
def health(body):
    return {"ok": True}

@handler("POST", "/api/login")
def login(body):
    # TODO: copy the exact request/response fields from the decompiled client.
    pid = str(body.get("device_id") or body.get("user_id") or "player1")
    p = get_player(pid)
    return {"status": "ok", "token": f"local-{pid}", "player": p,
            "server_time": int(time.time())}

# --------------------------------------------------------------- plumbing ---
def parse_body():
    raw = request.get_data()
    if not raw:
        return {}, ""
    try:
        return json.loads(raw), raw.decode("utf-8", "replace")
    except ValueError:
        pass
    if request.form:
        return request.form.to_dict(), raw.decode("utf-8", "replace")
    # Binary/protobuf/msgpack bodies end up here - logged as hex preview.
    return {}, "hex:" + raw[:512].hex()

def log_request(body_text, handled):
    rec = {
        "t": int(time.time()), "method": request.method, "path": request.path,
        "query": request.args.to_dict(), "handled": handled,
        "headers": dict(request.headers), "body": body_text[:20000],
    }
    with _lock, open(os.path.join(LOG_DIR, "requests.jsonl"), "a") as f:
        f.write(json.dumps(rec) + "\n")

def response_file(method, path):
    name = re.sub(r"[^A-Za-z0-9]+", "_", path.strip("/")) or "root"
    for ext in ("json", "bin", "txt"):
        fp = os.path.join(RESP_DIR, f"{method}_{name}.{ext}")
        if os.path.exists(fp):
            return fp
    return None

@app.route("/", defaults={"path": ""}, methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"])
@app.route("/<path:path>", methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"])
def catch_all(path):
    full = "/" + path
    key = (request.method, full.rstrip("/") or "/")
    body, body_text = parse_body()

    fn = HANDLERS.get(key)
    if fn:
        log_request(body_text, True)
        return jsonify(fn(body))

    fp = response_file(request.method, full)
    if fp:
        log_request(body_text, True)
        with open(fp, "rb") as f:
            data = f.read()
        mime = "application/json" if fp.endswith(".json") else "application/octet-stream"
        return Response(data, mimetype=mime)

    log_request(body_text, False)
    print(f"UNHANDLED  {request.method} {full}  query={dict(request.args)}  body={body_text[:120]!r}")
    return jsonify({"status": "ok", "stub": True})

if __name__ == "__main__":
    print("Private server on http://0.0.0.0:8080  (logs -> logs/requests.jsonl)")
    app.run(host="0.0.0.0", port=8080, threaded=True)
