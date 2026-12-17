# Power Rangers All Stars - revival toolkit

1. **Extract** the archive with 7-Zip. You should get an APK and an OBB/data folder.
2. **Decompile**: `jadx -d out_jadx the.apk` and `apktool d the.apk -o out_apktool`
3. **Scan**: `python scan_endpoints.py out_jadx out_apktool path/to/obb_or_assets --json report.json`
   -> shows backend hosts, API paths, and which SDKs (Firebase, PlayFab, Photon...) it uses.
4. **Run the server**: `pip install -r requirements.txt && python server.py`
5. **Point the client at it**
   - Plain http backend: patch the host in the APK (smali/strings) and rebuild + sign, or
   - Use `redirect_proxy.py` with mitmproxy (see file header for the Android cert caveat).
6. **Iterate**: launch the game, run `python summarize_log.py`, and implement each
   UNHANDLED endpoint as a `@handler` in server.py or a file in `responses/`
   (name format: `POST_api_login.json`).

If the game is Firebase/PlayFab-based, the "server" is a hosted service rather than
custom endpoints, and the approach changes (usually an offline patch is easier) - 
send me the scan report and I'll tell you which route fits.
