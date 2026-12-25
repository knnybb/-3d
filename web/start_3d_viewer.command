#!/bin/bash
cd "$(dirname "$0")" || exit 1

PY_BIN=""
for cand in /usr/bin/python3 /opt/homebrew/bin/python3 /usr/local/bin/python3 /Applications/Blender.app/Contents/Resources/5.3/python/bin/python3.13; do
  if [ -x "$cand" ]; then
    PY_BIN="$cand"
    break
  fi
done
if [ -z "$PY_BIN" ]; then
  PY_BIN="$(command -v python3)"
fi

exec "$PY_BIN" - << 'PYEOF'
import http.server
import socket
import socketserver
import subprocess
import threading
import time

def find_free_port(start=8890, end=8950):
    for p in range(start, end):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", p))
                return p
            except OSError:
                continue
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]

port = find_free_port()
base = "http://" + "127.0.0.1:" + str(port)
pbr_url = base + "/pbr_viewer.html"
gs_url = base + "/index.html"

print("==========================================")
print("  办公室高精度 3D 数字孪生 · 浏览器引擎")
print("  PBR 光追烘焙:", pbr_url)
print("  3DGS 实拍点云:", gs_url)
print("  按 Ctrl+C 可关闭本地服务")
print("==========================================", flush=True)

class ReusableTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True

def open_browser():
    time.sleep(0.8)
    subprocess.run(["open", pbr_url], check=False)

threading.Thread(target=open_browser, daemon=True).start()

handler = http.server.SimpleHTTPRequestHandler
with ReusableTCPServer(("127.0.0.1", port), handler) as httpd:
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n已关闭本地服务。")
PYEOF
