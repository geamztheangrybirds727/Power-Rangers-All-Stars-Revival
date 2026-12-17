"""
redirect_proxy.py - mitmproxy addon that sends the game's original backend
host(s) to your private server, so you don't have to patch the APK.

Run:
    pip install mitmproxy
    PR_HOSTS="api.example-game.com,cdn.example-game.com" \
    PR_TARGET_HOST=192.168.1.50 PR_TARGET_PORT=8080 \
    mitmdump -s redirect_proxy.py --listen-port 8888

Then set your phone/emulator Wi-Fi proxy to <this PC>:8888.

NOTE: Android 7+ apps ignore user-installed certificates by default. Use an
emulator/rooted device with the mitmproxy CA installed as a SYSTEM cert, or
patch the APK's network_security_config.xml (apktool makes this easy).
If the client uses plain http:// to its backend, none of this is needed.
"""
import os
from mitmproxy import http

HOSTS = {h.strip().lower() for h in os.environ.get("PR_HOSTS", "").split(",") if h.strip()}
TARGET_HOST = os.environ.get("PR_TARGET_HOST", "127.0.0.1")
TARGET_PORT = int(os.environ.get("PR_TARGET_PORT", "8080"))

def request(flow: http.HTTPFlow) -> None:
    host = flow.request.pretty_host.lower()
    if HOSTS and host not in HOSTS:
        return
    flow.request.headers["X-Original-Host"] = host
    flow.request.scheme = "http"
    flow.request.host = TARGET_HOST
    flow.request.port = TARGET_PORT
