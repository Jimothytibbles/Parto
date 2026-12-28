import json, os, socket, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

PAGE = Path(__file__).parent / "app/src/main/assets/index.html"
PROXY = "http://127.0.0.1:31415/v1/chat/completions"
MODEL = os.environ.get("MODEL", "auto")
SYSTEM = "You are the helper inside Parto, an ESP32-S3 and electronics reference. Be short, practical and safe."

class Handler(BaseHTTPRequestHandler):
    def send(self, code, body=b"", kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Key")
        self.end_headers()
        self.wfile.write(body)

    def fail(self, code, text):
        self.send(code, json.dumps({"error": text}).encode())

    def do_OPTIONS(self):
        self.send(204)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        else:
            self.send(404)

    def do_POST(self):
        if self.path != "/ai":
            return self.fail(404, "Not found")
        key = self.headers.get("X-Key", "").strip()
        if not key:
            return self.fail(401, "Enter your API key")
        try:
            size = int(self.headers.get("Content-Length", 0))
            if size > 100_000:
                return self.fail(413, "Message too long")
            messages = json.loads(self.rfile.read(size))["messages"]
            data = json.dumps({"model": MODEL, "messages": [{"role": "system", "content": SYSTEM}] + messages}).encode()
            req = urllib.request.Request(PROXY, data, {"Content-Type": "application/json", "Authorization": "Bearer " + key})
            with urllib.request.urlopen(req, timeout=90) as r:
                reply = json.load(r)["choices"][0]["message"]["content"]
            self.send(200, json.dumps({"reply": reply}).encode())
        except urllib.error.HTTPError as e:
            print("Proxy error:", e.code)
            self.fail(502, "The proxy rejected that API key" if e.code in (401, 403) else f"Proxy error {e.code}")
        except Exception as e:
            print("AI error:", e)
            self.fail(502, "The proxy did not answer. Check the PC window.")

def lan_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"

print(f"\nPhone address: http://{lan_ip()}:8000\nCtrl+C to stop.\n")
ThreadingHTTPServer(("0.0.0.0", 8000), Handler).serve_forever()
