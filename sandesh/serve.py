#!/usr/bin/env python3
"""Sandesh serve - find devices on your Wi-Fi and share files with one tap.

    python3 serve.py
    python3 serve.py --port 8100

Open the printed address on every device on the same network. Each device
shows up in "Devices near you"; tap one to connect. Signaling and media
range requests stay on this machine, files travel device-to-device over
WebRTC. Needs only Python 3.7+, no install, no internet.
"""
import argparse
import base64
import ipaddress
import json
import mimetypes
import os
import queue
import re
import secrets
import socket
import sys
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = os.path.join(ROOT, 'sandesh', 'index.html')
TTL = 60                      # drop a device after this many seconds of silence
MAX_SIGNAL = 256 * 1024
MAX_MEDIA_CHUNK = 2 * 1024 * 1024

devices = {}                  # id -> {id, name, token, seen, q}
pending = {}                  # rid -> queue.Queue (one media range request)
lock = threading.Lock()


def prune():
    now = time.time()
    with lock:
        gone = [k for k, d in devices.items() if now - d['seen'] > TTL]
        for k in gone:
            del devices[k]
    if gone:
        broadcast_peers()


def broadcast_peers():
    with lock:
        peers = [{'id': d['id'], 'name': d['name']} for d in devices.values()]
        targets = list(devices.values())
    for d in targets:
        d['q'].put(('peers', peers))


def drop_device(did, token, signal_bye=False):
    with lock:
        d = devices.get(did)
        if not d or (token and d['token'] != token):
            return
        del devices[did]
        if signal_bye:
            d['q'].put(('bye', {}))
    broadcast_peers()


def lan_addresses():
    found = []
    try:  # the address the OS would use to reach the internet - no packet sent
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('10.255.255.255', 1))
        found.append(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            found.append(info[4][0])
    except OSError:
        pass
    out = []
    for ip in found:
        if not ip.startswith('127.') and not ip.startswith('169.254.') and ip not in out:
            out.append(ip)
    return out


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    server_version = 'SandeshServe'

    def log_message(self, fmt, *args):
        pass  # SSE + media range requests are noisy

    def host_ok(self):
        """Refuse odd Host headers (DNS rebinding from a random web page)."""
        host = (self.headers.get('Host') or '').strip().lower()
        if host.startswith('['):
            host = host[1:].split(']')[0]
        elif host.count(':') == 1:
            host = host.rsplit(':', 1)[0]
        if host in self.server.allowed_hosts or host.endswith('.local'):
            return True
        try:
            ipaddress.ip_address(host)
            return True
        except ValueError:
            return False

    def reply(self, code, body=b'', ctype='text/plain; charset=utf-8', extra=None, head=False):
        if isinstance(body, str):
            body = body.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Cache-Control', 'no-store')
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if not head:
            try:
                self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError):
                self.close_connection = True

    def send_error(self, code, message=None, explain=None):
        self.close_connection = True
        try:
            self.reply(code, '%d %s\n' % (code, message or ''), head=self.command == 'HEAD')
        except OSError:
            pass

    def body_json(self):
        """Only accept application/json: cross-origin POSTs then need CORS preflight."""
        ctype = self.headers.get('Content-Type', '').lower()
        if not ctype.startswith('application/json'):
            return None
        try:
            n = int(self.headers.get('Content-Length', '0') or 0)
        except ValueError:
            return None
        if n <= 0 or n > MAX_SIGNAL:
            return None
        try:
            data = json.loads(self.rfile.read(n))
        except (ValueError, OSError):
            return None
        return data if isinstance(data, dict) else None

    def authed(self, body):
        did, token = body.get('id') or body.get('from'), body.get('token')
        if not isinstance(did, str) or not isinstance(token, str):
            return None
        with lock:
            d = devices.get(did)
        return d if d and d['token'] == token else None

    # ---- static files ---------------------------------------------------
    def serve_static(self, urlpath, head=False):
        p = urllib.parse.unquote(urlpath.split('?', 1)[0].split('#', 1)[0])
        if p in ('/', '/sandesh', '/sandesh/'):
            path = PAGE
        elif p.startswith('/assets/') or p in ('/favicon.svg', '/site.webmanifest'):
            path = os.path.join(ROOT, p.lstrip('/'))
        else:
            return self.send_error(404, 'Not found')
        real = os.path.realpath(path)
        if not (real == ROOT or real.startswith(ROOT + os.sep)) or os.path.basename(real).startswith('.'):
            return self.send_error(404, 'Not found')
        if not os.path.isfile(real):
            return self.send_error(404, 'Not found')
        try:
            with open(real, 'rb') as f:
                body = f.read()
        except OSError:
            return self.send_error(404, 'Not found')
        ctype = mimetypes.guess_type(real)[0] or 'application/octet-stream'
        if ctype.startswith('text/') or ctype in ('application/javascript', 'application/json'):
            ctype += '; charset=utf-8'
        self.reply(200, body, ctype, head=head)

    # ---- API ------------------------------------------------------------
    def api_hello(self):
        body = self.body_json()
        name = body.get('name') if body else None
        if not isinstance(name, str):
            return self.send_error(400, 'Name required')
        name = re.sub(r'\s+', ' ', name.strip())[:80] or 'Device'
        prune()
        did, token = secrets.token_urlsafe(9), secrets.token_urlsafe(18)
        with lock:
            devices[did] = {'id': did, 'name': name, 'token': token,
                            'seen': time.time(), 'q': queue.Queue()}
        broadcast_peers()
        self.reply(200, json.dumps({'id': did, 'token': token}), 'application/json')

    def api_events(self, query):
        q = urllib.parse.parse_qs(query)
        did = (q.get('id') or [''])[0]
        token = (q.get('token') or [''])[0]
        with lock:
            d = devices.get(did)
        if not d or d['token'] != token:
            return self.send_error(403, 'Forbidden')
        d['seen'] = time.time()
        self.send_response(200)
        self.send_header('Content-Type', 'text/event-stream; charset=utf-8')
        self.send_header('Cache-Control', 'no-cache')
        self.send_header('X-Accel-Buffering', 'no')
        self.end_headers()

        def push(kind, payload):
            self.wfile.write(('event: %s\ndata: %s\n\n' % (kind, json.dumps(payload))).encode())
            self.wfile.flush()

        with lock:
            peers = [{'id': x['id'], 'name': x['name']} for x in devices.values()]
        try:
            push('peers', peers)
            while True:
                try:
                    kind, payload = d['q'].get(timeout=15)
                except queue.Empty:
                    d['seen'] = time.time()
                    prune()
                    self.wfile.write(b': keep-alive\n\n')
                    self.wfile.flush()
                    continue
                if kind == 'bye':
                    break
                d['seen'] = time.time()
                push(kind, payload)
        except (BrokenPipeError, ConnectionResetError, OSError):
            self.close_connection = True
        drop_device(did, token)

    def api_signal(self):
        body = self.body_json()
        sender = self.authed(body or {})
        to, data = (body or {}).get('to'), (body or {}).get('data')
        if not sender or not isinstance(to, str) or not isinstance(data, dict):
            return self.send_error(400, 'Bad request')
        with lock:
            target = devices.get(to)
        if not target:
            return self.send_error(404, 'Peer gone')
        target['q'].put(('signal', {'from': sender['id'], 'data': data}))
        self.reply(200, '{}', 'application/json')

    def api_stream(self):
        body = self.body_json()
        sender = self.authed(body or {})
        if not sender:
            return self.send_error(403, 'Forbidden')
        rid, raw = (body or {}).get('rid'), (body or {}).get('data')
        if not isinstance(rid, str) or not isinstance(raw, str) or len(raw) > 4 * MAX_MEDIA_CHUNK:
            return self.send_error(400, 'Bad request')
        with lock:
            q = pending.pop(rid, None)
        if not q:
            return self.send_error(404, 'No such request')
        q.put(raw)
        self.reply(200, '{}', 'application/json')

    # ---- media range proxy ---------------------------------------------
    def stream_media(self, urlpath, query):
        query = urllib.parse.parse_qs(query)
        m = re.match(r'^/stream/([^/]+)/([^/]+)/([^/]+)$', urlpath)
        if not m:
            return self.send_error(404, 'Not found')
        owner, fid, name = (urllib.parse.unquote(x) for x in m.groups())
        with lock:
            sharer = devices.get(owner)
        if not sharer:
            return self.send_error(404, 'Sharer offline')
        q = query
        size = int((q.get('s') or ['0'])[0] or 0)
        mime = (q.get('t') or [''])[0]
        ctype = mime if mime.startswith(('video/', 'audio/')) else 'application/octet-stream'
        start, end = 0, min(size, MAX_MEDIA_CHUNK) - 1
        rng = self.headers.get('Range', '')
        mr = re.fullmatch(r'bytes=(\d*)-(\d*)', rng.strip())
        if mr and size > 0:
            a, b = mr.group(1), mr.group(2)
            if a:
                start = min(int(a), size - 1)
                end = size - 1 if not b else min(int(b), size - 1)
            elif b:  # suffix range: last N bytes
                start, end = max(0, size - int(b)), size - 1
            end = min(end, start + MAX_MEDIA_CHUNK - 1)
        if end < start or size <= 0:
            return self.reply(416, b'', extra={'Content-Range': 'bytes */%d' % max(0, size)})
        rid = secrets.token_urlsafe(12)
        box = queue.Queue(maxsize=1)
        with lock:
            pending[rid] = box
        sharer['q'].put(('signal', {'from': 'server', 'data': {
            't': 'httpreq', 'rid': rid, 'fid': fid, 'start': start, 'end': end}}))
        try:
            raw = box.get(timeout=20)
        except queue.Empty:
            return self.send_error(504, 'Sharer did not respond')
        finally:
            with lock:
                pending.pop(rid, None)
        try:
            body = base64.b64decode(raw)
        except Exception:
            return self.send_error(502, 'Bad media data')
        extra = {'Accept-Ranges': 'bytes', 'Content-Disposition': 'inline',
                 'Cache-Control': 'no-cache'}
        if rng:
            extra['Content-Range'] = 'bytes %d-%d/%d' % (start, start + len(body) - 1, size)
        if ctype == 'application/octet-stream':
            extra['Content-Security-Policy'] = 'sandbox'
        self.reply(206 if rng else 200, body, ctype, extra=extra)

    # ---- dispatch -------------------------------------------------------
    def do_GET(self):
        if not self.host_ok():
            return self.send_error(403, 'Forbidden')
        u = urllib.parse.urlsplit(self.path)
        if u.path == '/api/events':
            return self.api_events(u.query)
        if u.path.startswith('/stream/'):
            return self.stream_media(u.path, u.query)
        self.serve_static(u.path)

    def do_HEAD(self):
        if not self.host_ok():
            return self.send_error(403, 'Forbidden')
        self.serve_static(urllib.parse.urlsplit(self.path).path, head=True)

    def do_POST(self):
        if not self.host_ok():
            return self.send_error(403, 'Forbidden')
        path = urllib.parse.urlsplit(self.path).path
        if path == '/api/hello':
            self.api_hello()
        elif path == '/api/signal':
            self.api_signal()
        elif path == '/api/stream':
            self.api_stream()
        elif path in ('/api/ping', '/api/bye'):
            body = self.body_json()
            d = self.authed(body or {})
            if not d:
                return self.send_error(403, 'Forbidden')
            d['seen'] = time.time()
            if path == '/api/bye':
                drop_device(d['id'], d['token'], signal_bye=True)
            prune()
            self.reply(200, '{}', 'application/json')
        else:
            self.send_error(404, 'Not found')

    def do_OPTIONS(self):
        self.send_error(405, 'Method not allowed')  # no CORS: web pages can't drive us


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main():
    ap = argparse.ArgumentParser(description='Sandesh - nearby devices, one-tap file transfer.')
    ap.add_argument('-p', '--port', type=int, default=8100)
    ap.add_argument('--bind', default='0.0.0.0')
    args = ap.parse_args()

    srv = None
    for port in range(args.port, args.port + 10):
        try:
            srv = Server((args.bind, port), Handler)
            break
        except OSError:
            continue
    if not srv:
        sys.exit('Port %d (and the next 9) are busy. Try --port 9000.' % args.port)
    host = socket.gethostname().lower()
    srv.allowed_hosts = {'localhost', host, host.split('.')[0]}

    print('\nSandesh serve - nearby device transfer')
    print('  this computer : http://localhost:%d' % port)
    for ip in lan_addresses():
        print('  same Wi-Fi    : http://%s:%d' % (ip, port))
    print('\nOpen that address on every device. Ctrl+C to stop.\n')
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print('\nStopped.')
    finally:
        srv.server_close()


if __name__ == '__main__':
    main()
