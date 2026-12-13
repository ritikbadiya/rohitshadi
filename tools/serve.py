#!/usr/bin/env python3
"""
Local preview server for the wedding site, reachable from any phone on the same Wi-Fi.

    python tools/serve.py            # then open the printed http://192.168.x.x:8000 on the phone
    python tools/serve.py 8080       # another port

- Saving tools/build.py rebuilds the site; saving any CSS, JS, HTML or asset file is picked up too.
- Open pages reload by themselves after every change (a tiny script is added to pages served here,
  never to the files themselves), so the phone always shows the latest version.
- Nothing is cached, and private files (PATRIKA.pdf, print/, .git) are never served.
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

# Not served on the network: the printed patrika, the office PDF folder and git internals.
BLOCKED = ("/.git", "/print", "/patrika", "/__pycache__", "/tools/__pycache__")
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
    while True:
        time.sleep(0.6)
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
        super().do_GET()


def main():
    handler = functools.partial(Handler, directory=ROOT)
    server = http.server.ThreadingHTTPServer(("0.0.0.0", PORT), handler)
    threading.Thread(target=watch, daemon=True).start()
    ip = lan_ip()
    print(f"Serving {ROOT}\n  on this computer: http://localhost:{PORT}/\n  on your phone:    http://{ip}:{PORT}/"
          f"\n(same Wi-Fi; pages reload by themselves after each change. Ctrl+C stops.)", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
