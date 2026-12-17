#!/usr/bin/env python3
"""
Local preview server for the wedding site, reachable from any phone on the same Wi-Fi.

    python tools/serve.py            # then open the printed address on the phone
    python tools/serve.py 8080       # another port

- On the phone open the address it prints. It can change when the laptop joins another network:
  open http://localhost:8000/__qr on the laptop and scan the QR code with the phone instead of typing.

- Saving tools/build.py rebuilds the site; saving any CSS, JS, HTML or asset file is picked up too.
- Open pages reload by themselves after every change (a tiny script is added to pages served here,
  never to the files themselves), so the phone always shows the latest version.
- Nothing is cached, and private files (PATRIKA.pdf, .git) are never served.
- The office PDF: http://<address>:8000/print/Rohit-Bulbul-Wedding-Invitation.pdf
Stop it with Ctrl+C.
"""
import functools
import http.server
import os
import socket
import subprocess
import sys
import threading
import time
import urllib.parse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "tools", "build.py")
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000

# Not served on the network: the printed patrika (phone numbers, family lists) and git internals.
# The office invitation in print/ is served, to check it on the phone:
# http://<address>:8000/print/Rohit-Bulbul-Wedding-Invitation.pdf
BLOCKED = ("/.git", "/patrika", "/__pycache__", "/tools/__pycache__")
WATCH_SKIP = {".git", "print", "__pycache__", ".claude"}

RELOAD_JS = b"""<script>/* live reload (local preview only) */
(function () {
  var seen = null;
  setInterval(function () {
    fetch('/__version', { cache: 'no-store' }).then(function (r) { return r.text(); }).then(function (v) {
      if (seen === null) seen = v; else if (v !== seen) location.reload();
    }).catch(function () {});
  }, 1000);
})();
</script>"""

version = str(time.time())


def lan_ip():
    """This computer's address on the Wi-Fi (no traffic is sent; it only asks the OS for a route)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def qr_svg(text):
    try:
        import cv2
    except ImportError:
        return ""
    enc = cv2.QRCodeEncoder.create() if hasattr(cv2.QRCodeEncoder, "create") else cv2.QRCodeEncoder_create()
    m = enc.encode(text)
    n = m.shape[0]
    path = "".join(f"M{x} {y}h1v1h-1z" for y in range(n) for x in range(n) if m[y, x] == 0)
    return (f'<svg viewBox="-2 -2 {n + 4} {n + 4}" shape-rendering="crispEdges"><rect x="-2" y="-2" width="{n + 4}" '
            f'height="{n + 4}" fill="#fff"/><path d="{path}" fill="#1d3b53"/></svg>')


def qr_page():
    """Open on the laptop, scan with the phone: no typing the address."""
    ip_url = f"http://{lan_ip()}:{PORT}/"
    cards = f'<figure>{qr_svg(ip_url)}<figcaption>Same Wi-Fi<br><b>{ip_url}</b></figcaption></figure>'
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Open on your phone</title><style>
body{{margin:0;font:16px/1.5 system-ui,sans-serif;color:#1d3b53;background:linear-gradient(160deg,#fff1e6,#e6f4fb);text-align:center}}
h1{{font-weight:600;margin:28px 0 4px}} p{{margin:0 0 20px;color:#5d6d7e}}
main{{display:flex;flex-wrap:wrap;justify-content:center;gap:28px;padding:0 16px 32px}}
figure{{margin:0;padding:18px;background:#fff;border-radius:20px;box-shadow:0 10px 30px rgba(31,78,107,.12)}}
svg{{display:block;width:260px;height:260px}} figcaption{{margin-top:10px;font-size:14px}}
</style></head><body><h1>Scan with your phone camera</h1>
<p>Phone and laptop on the same Wi-Fi.</p>
<main>{cards}</main></body></html>""".encode()


def rebuild():
    r = subprocess.run([sys.executable, BUILD], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    if r.returncode:
        print("  ! build failed:\n" + (r.stderr or r.stdout)[-1500:], flush=True)
    else:
        print("  rebuilt", flush=True)


def snapshot():
    stamps = {}
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in WATCH_SKIP]
        for f in files:
            if f.lower().endswith((".pdf", ".pyc")):
                continue
            p = os.path.join(base, f)
            try:
                stamps[p] = os.stat(p).st_mtime
            except OSError:
                pass
    return stamps


def watch():
    global version
    last = snapshot()
    ip, ticks = lan_ip(), 0
    while True:
        time.sleep(0.6)
        ticks += 1
        if ticks % 8 == 0 and lan_ip() != ip:      # the laptop joined another network
            ip = lan_ip()
            print(time.strftime("%H:%M:%S"), f"new network: phone address is now http://{ip}:{PORT}/"
                  f"  (QR at http://localhost:{PORT}/__qr)", flush=True)
        now = snapshot()
        if now == last:
            continue
        changed = [p for p in set(now) | set(last) if now.get(p) != last.get(p)]
        names = ", ".join(sorted(os.path.relpath(p, ROOT) for p in changed)[:4])
        print(time.strftime("%H:%M:%S"), "changed:", names, flush=True)
        if BUILD in changed:
            rebuild()
            now = snapshot()          # the build's own output shouldn't trigger a second round
        last = now
        version = str(time.time())


class Handler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def log_message(self, fmt, *args):   # keep the console for changes and errors
        if args and str(args[1])[:1] in "45":
            super().log_message(fmt, *args)

    def do_GET(self):
        path = urllib.parse.unquote(self.path.split("?", 1)[0].split("#", 1)[0])
        if path == "/__qr":
            body = qr_page()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path == "/__version":
            body = version.encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if path.lower().startswith(BLOCKED):
            self.send_error(404)
            return
        if path.endswith("/"):
            path += "index.html"
        if path.endswith(".html"):
            file = os.path.join(ROOT, path.lstrip("/").replace("/", os.sep))
            file = os.path.normpath(file)
            if file.startswith(ROOT) and os.path.isfile(file):
                with open(file, "rb") as fh:
                    body = fh.read().replace(b"</body>", RELOAD_JS + b"</body>", 1)
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
        if self.headers.get("Range", "").startswith("bytes="):
            file = os.path.normpath(os.path.join(ROOT, path.lstrip("/").replace("/", os.sep)))
            if file.startswith(ROOT) and os.path.isfile(file):
                self.send_range(file, self.headers["Range"][6:])
                return
        super().do_GET()

    def send_range(self, file, spec):
        """Partial content (206): iPhone Safari plays audio only from servers that send byte ranges."""
        size = os.path.getsize(file)
        first, _, last = spec.split(",")[0].strip().partition("-")
        try:
            if first:
                start, end = int(first), min(int(last), size - 1) if last else size - 1
            else:
                start, end = max(0, size - int(last)), size - 1
        except ValueError:
            start, end = 0, size - 1
        if start > end:
            self.send_response(416)
            self.send_header("Content-Range", f"bytes */{size}")
            self.end_headers()
            return
        self.send_response(206)
        self.send_header("Content-Type", self.guess_type(file))
        self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        try:
            with open(file, "rb") as fh:
                fh.seek(start)
                left = end - start + 1
                while left > 0:
                    chunk = fh.read(min(1 << 16, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
        except ConnectionError:      # the phone stopped this request to ask for another range
            pass


def main():
    handler = functools.partial(Handler, directory=ROOT)
    server = http.server.ThreadingHTTPServer(("0.0.0.0", PORT), handler)
    threading.Thread(target=watch, daemon=True).start()
    ip = lan_ip()
    print(f"Serving {ROOT}\n  on this computer: http://localhost:{PORT}/"
          f"\n  on your phone:    http://{ip}:{PORT}/   (changes with the network)"
          f"\n  QR code to scan:  http://localhost:{PORT}/__qr"
          f"\n(same Wi-Fi; pages reload by themselves after each change. Ctrl+C stops.)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
