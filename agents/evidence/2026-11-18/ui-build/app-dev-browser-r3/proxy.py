"""Localhost GET proxy to the dev App that adds the Authorization header read from a mode-600 file."""
import sys, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UPSTREAM, HEADER_FILE, PORT = sys.argv[1], sys.argv[2], int(sys.argv[3])
NAME, VALUE = open(HEADER_FILE).read().strip().split(": ", 1)

class H(BaseHTTPRequestHandler):
    def do_GET(self):
        req = urllib.request.Request(UPSTREAM + self.path, headers={NAME: VALUE})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                code, body, ctype = r.status, r.read(), r.headers.get("content-type", "")
        except urllib.error.HTTPError as e:
            code, body, ctype = e.code, e.read(), e.headers.get("content-type", "")
        self.send_response(code); self.send_header("content-type", ctype); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a):
        sys.stderr.write("%s\n" % (a[0] % a[1:]))

ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
