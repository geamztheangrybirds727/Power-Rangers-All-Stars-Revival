#!/usr/bin/env python3
"""
scan_endpoints.py - find server hosts, URLs, API paths and SDK hints in a
decompiled APK (jadx / apktool output), plus OBB/asset folders.

Usage:
    python scan_endpoints.py <dir> [<dir> ...] [--json report.json]

Tip: run it on the jadx output, the apktool output AND the extracted
OBB/assets. Unity IL2CPP games keep most strings in
assets/bin/Data/Managed/Metadata/global-metadata.dat - it is scanned too.
"""
import argparse, json, os, re, sys
from collections import Counter, defaultdict

TEXT_EXT = {".java", ".smali", ".xml", ".json", ".txt", ".cs", ".js", ".html",
            ".plist", ".properties", ".yml", ".yaml", ".cfg", ".ini", ".kt", ".csv"}
BIN_EXT = {".dat", ".so", ".dll", ".bin", ".assets", ".unity3d", ".bundle",
           ".obb", ".resource", ".resS", ".dex", ""}
MAX_BIN = 300 * 1024 * 1024  # skip single binaries larger than this

URL_RE = re.compile(rb"https?://[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%\-{}]{4,200}")
PATH_RE = re.compile(rb"[\"'](/[A-Za-z0-9_\-]+(?:/[A-Za-z0-9_\-{}.]+){1,6})[\"']")

NOISE_HOSTS = ("schemas.android.com", "www.w3.org", "schemas.xmlsoap.org",
               "xmlpull.org", "apache.org", "ns.adobe.com", "example.com",
               "developer.android.com", "www.apache.org", "java.sun.com",
               "play.google.com", "github.com", "localhost", "unity3d.com/license")

SDK_HINTS = {
    "firebase": b"firebase", "playfab": b"playfab", "photon": b"photon",
    "gamesparks": b"gamesparks", "unity": b"UnityEngine", "il2cpp": b"il2cpp",
    "facebook sdk": b"facebook", "google play games": b"games.google",
    "appsflyer": b"appsflyer", "adjust": b"adjust.com", "unity ads": b"unityads",
    "admob": b"admob", "mongodb/realm": b"realm", "socket.io": b"socket.io",
    "protobuf": b"protobuf", "msgpack": b"msgpack", "websocket": b"websocket",
    "cocos2d": b"cocos2d", "unreal": b"UnrealEngine",
}

def host_of(url: str) -> str:
    return re.sub(r"^https?://", "", url).split("/")[0].split(":")[0].lower()

def scan_file(path, urls, paths, sdks, where):
    ext = os.path.splitext(path)[1].lower()
    try:
        size = os.path.getsize(path)
        if size > MAX_BIN or (ext not in TEXT_EXT and ext not in BIN_EXT):
            return
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return
    rel = path
    for m in URL_RE.finditer(data):
        u = m.group(0).decode("latin-1").rstrip(".,;)'\"")
        if not any(n in u for n in NOISE_HOSTS):
            urls[u].add(rel)
    for m in PATH_RE.finditer(data):
        paths[m.group(1).decode("latin-1")].add(rel)
    low = data.lower()
    for name, needle in SDK_HINTS.items():
        if needle.lower() in low:
            sdks[name] += 1

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dirs", nargs="+")
    ap.add_argument("--json", help="write full report to this file")
    a = ap.parse_args()

    urls, paths, sdks = defaultdict(set), defaultdict(set), Counter()
    n = 0
    for d in a.dirs:
        for root, _, files in os.walk(d):
            for fn in files:
                scan_file(os.path.join(root, fn), urls, paths, sdks, d)
                n += 1
                if n % 2000 == 0:
                    print(f"  ...scanned {n} files", file=sys.stderr)

    hosts = Counter(host_of(u) for u in urls)
    print(f"\nScanned {n} files\n")
    print("=== HOSTS (most referenced first) ===")
    for h, c in hosts.most_common(40):
        print(f"{c:4d}  {h}")
    print("\n=== URLS (first 80) ===")
    for u in sorted(urls)[:80]:
        print(u)
    print("\n=== API-LIKE PATHS (first 80) ===")
    for p in sorted(paths, key=lambda x: -len(paths[x]))[:80]:
        print(p)
    print("\n=== SDK / ENGINE HINTS ===")
    for s, c in sdks.most_common():
        print(f"{c:4d} files  {s}")

    if a.json:
        with open(a.json, "w") as f:
            json.dump({"hosts": hosts,
                       "urls": {u: sorted(v)[:5] for u, v in urls.items()},
                       "paths": {p: sorted(v)[:5] for p, v in paths.items()},
                       "sdks": sdks}, f, indent=2)
        print(f"\nFull report written to {a.json}")

if __name__ == "__main__":
    main()
