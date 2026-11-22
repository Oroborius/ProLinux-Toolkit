#!/usr/bin/env python3
"""Local stand-in for dispatchosglobal.yuanshen.com:443 (only visible to the game via Game.sh's
bwrap /etc/hosts overlay). HoYo now returns an EMPTY body for query_security_file?file_key=OSRELWin7.0.0,
which leaves the 7.0.0 anticheat in strict mode -> "initDriver Failed [4,643,0]" under Wine.
Serving the 7.1.0 payload instead lets the client boot. Everything else is proxied to LunaGC (:8088).

The 7.1.0 payload is HoYo's file; fetch it yourself with bin/fetch-security-file.sh into secfile/.
TLS cert/key are generated once by Game.sh/fetch into secfile/ (self-signed; the client does not
verify dispatch cert pinning on this path).
"""
import ssl, sys, os, http.server, datetime, urllib.request, urllib.error
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'secfile')
LOG = os.path.join(D, '..', 'logs', 'secsrv.log')
PAYLOAD = os.environ.get('SEC_PAYLOAD', 'OSRELWin7.1.0.bin')
def log(*a):
    with open(LOG, 'a') as f: print(datetime.datetime.now().strftime('%H:%M:%S'), *a, file=f)
class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def do(self):
        n = int(self.headers.get('Content-Length', 0) or 0); body = self.rfile.read(n) if n else None
        code, ctype = 200, 'application/octet-stream'
        if 'query_security_file' in self.path:
            data = open(os.path.join(D, PAYLOAD), 'rb').read()
        else:
            try:
                req = urllib.request.Request('http://127.0.0.1:8088' + self.path, data=body, method=self.command)
                with urllib.request.urlopen(req, timeout=10) as r:
                    data, code, ctype = r.read(), r.status, r.headers.get('Content-Type', ctype)
            except urllib.error.HTTPError as e: data, code = e.read(), e.code
            except Exception as e: data, code = b'', 502; log('proxy error', repr(e))
        log(self.command, self.path[:120], '->', code, len(data))
        self.send_response(code); self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(data))); self.end_headers(); self.wfile.write(data)
    do_GET = do_POST = do
    def log_message(self, *a): pass
class S(http.server.ThreadingHTTPServer):
    def handle_error(self, req, addr): log('ERR', repr(sys.exc_info()[1]))
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.load_cert_chain(D + '/cert.pem', D + '/key.pem')
s = S(('127.0.0.1', 443), H); s.socket = ctx.wrap_socket(s.socket, server_side=True, do_handshake_on_connect=False)
log('listening on 127.0.0.1:443, payload', PAYLOAD); s.serve_forever()
