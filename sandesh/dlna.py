#!/usr/bin/env python3
"""Cast a local file to any DLNA renderer on your Wi-Fi.

    python3 dlna.py --list                 # find TVs/renderers
    python3 dlna.py movie.mp4              # play now
    python3 dlna.py ep02.mp4 --next        # queue behind whatever is playing
    python3 dlna.py movie.mp4 --device TV  # pick a renderer by name

Serves the file with Range support and drives AVTransport over SOAP.
Needs Python 3.7+ and requests (already installed). No new dependencies.
"""
import argparse
import mimetypes
import os
import re
import socket
import sys
import time
import urllib.parse
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from xml.sax.saxutils import escape

import requests

ST = 'urn:schemas-upnp-org:device:MediaRenderer:1'
AV = 'urn:schemas-upnp-org:service:AVTransport:1'
MSEARCH = ('M-SEARCH * HTTP/1.1\r\nHOST: 239.255.255.250:1900\r\n'
           'MAN: "ssdp:discover"\r\nMX: 2\r\nST: %s\r\n\r\n' % ST)


def lan_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(('10.255.255.255', 1))  # no packet is sent
        return s.getsockname()[0]
    except OSError:
        return '127.0.0.1'
    finally:
        s.close()


def discover(timeout=3):
    """SSDP M-SEARCH -> [(friendly name, AVTransport control URL), ...]."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_MULTICAST_TTL, 2)
    sock.settimeout(timeout)
    sock.sendto(MSEARCH.encode(), ('239.255.255.250', 1900))
    urls = set()
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            data, _ = sock.recvfrom(4096)
        except socket.timeout:
            break
        for line in data.decode(errors='ignore').splitlines():
            if line.lower().startswith('location:'):
                urls.add(line.split(':', 1)[1].strip())
    sock.close()

    out = []
    for loc in urls:
        try:
            root = ET.fromstring(requests.get(loc, timeout=3).content)
            ns = {'u': 'urn:schemas-upnp-org:device-1-0'}
            name = root.findtext('.//u:friendlyName', default='Renderer', namespaces=ns)
            svc = root.find('.//u:service[u:serviceType="%s"]/u:controlURL' % AV, ns)
            if svc is not None and svc.text:
                out.append((name, urllib.parse.urljoin(loc, svc.text)))
        except Exception:
            pass
    return out


def soap(url, action, **args):
    body = ('<?xml version="1.0"?><s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/" '
            's:encodingStyle="http://schemas.xmlsoap.org/soap/encoding/"><s:Body>'
            '<u:%s xmlns:u="%s">%s</u:%s></s:Body></s:Envelope>' % (
                action, AV, ''.join('<%s>%s</%s>' % (k, escape(str(v)), k) for k, v in args.items()), action))
    r = requests.post(url, data=body.encode(), headers={
        'Content-Type': 'text/xml; charset="utf-8"',
        'SOAPACTION': '"%s#%s"' % (AV, action), 'Connection': 'close'}, timeout=5)
    if r.status_code >= 300 or '<s:Fault' in r.text:
        raise RuntimeError('%s failed: %s' % (action, re.sub(r'<[^>]+>', ' ', r.text).strip()[:200]))


def metadata(url, mime):
    kind = 'audio' if mime.startswith('audio/') else 'video'
    return ('<DIDL-Lite xmlns="urn:schemas-upnp-org:metadata-1-0/DIDL-Lite/" '
            'xmlns:dc="http://purl.org/dc/elements/1.1/" '
            'xmlns:upnp="urn:schemas-upnp-org:metadata-1-0/upnp/">'
            '<item id="0" parentID="-1" restricted="1"><dc:title>Stream</dc:title>'
            '<upnp:class>object.item.%sItem</upnp:class>'
            '<res protocolInfo="http-get:*:%s:*">%s</res></item></DIDL-Lite>' % (kind, mime, escape(url)))


def serve(path, mime, port):
    size = os.path.getsize(path)

    class Handler(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, *args):
            pass  # every seek is another request; stay quiet

        def do_GET(self):
            start, end, status = 0, size - 1, 200
            rng = self.headers.get('Range', '')
            m = re.fullmatch(r'bytes=(\d+)-(\d*)', rng.strip())
            if m:
                start, end, status = int(m.group(1)), min(int(m.group(2) or size - 1), size - 1), 206
            elif rng.startswith('bytes=-'):
                start, end, status = max(0, size - int(rng[7:])), size - 1, 206
            if start >= size or end < start:
                self.send_response(416)
                self.send_header('Content-Range', 'bytes */%d' % size)
                self.send_header('Content-Length', '0')
                self.end_headers()
                return
            self.send_response(status)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(end - start + 1))
            self.send_header('Accept-Ranges', 'bytes')
            self.send_header('Connection', 'close')
            if status == 206:
                self.send_header('Content-Range', 'bytes %d-%d/%d' % (start, end, size))
            self.end_headers()
            left = end - start + 1
            with open(path, 'rb') as f:
                f.seek(start)
                while left > 0:
                    chunk = f.read(min(256 * 1024, left))
                    if not chunk:
                        break
                    try:
                        self.wfile.write(chunk)
                    except (BrokenPipeError, ConnectionResetError):
                        break  # TV seeked or stopped
                    left -= len(chunk)

    server = ThreadingHTTPServer(('0.0.0.0', port), Handler)
    server.daemon_threads = True
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print('\nStopped.')
    finally:
        server.server_close()


def main():
    ap = argparse.ArgumentParser(description='Cast a local file to a DLNA renderer.')
    ap.add_argument('file', nargs='?', help='video or audio file to cast')
    ap.add_argument('--list', action='store_true', help='list renderers and exit')
    ap.add_argument('--device', help='friendly name (or part of it) to target')
    ap.add_argument('--port', type=int, default=8123, help='HTTP port (default 8123)')
    ap.add_argument('--next', action='store_true', help='queue behind the current item instead of playing now')
    args = ap.parse_args()

    renderers = discover()
    if args.list or not args.file:
        for name, url in renderers:
            print('%s  ->  %s' % (name, url))
        if not renderers:
            print('No renderer found. Is the TV on and on the same Wi-Fi?')
        return
    if not renderers:
        sys.exit('No DLNA renderer found. Try --list.')

    matches = [r for r in renderers if not args.device or args.device.lower() in r[0].lower()]
    if not matches:
        sys.exit('No renderer matching %r. Try --list.' % args.device)
    name, control = matches[0]

    path = os.path.abspath(args.file)
    if not os.path.isfile(path):
        sys.exit('Not a file: %s' % args.file)
    mime = mimetypes.guess_type(path)[0] or 'application/octet-stream'
    url = 'http://%s:%d/%s' % (lan_ip(), args.port, urllib.parse.quote(os.path.basename(path)))
    meta = metadata(url, mime)

    if args.next:
        soap(control, 'SetNextAVTransportURI', InstanceID='0', NextURI=url, NextURIMetaData=meta)
        print('Queued next on %s: %s' % (name, os.path.basename(path)))
    else:
        soap(control, 'SetAVTransportURI', InstanceID='0', CurrentURI=url, CurrentURIMetaData=meta)
        soap(control, 'Play', InstanceID='0', Speed='1')
        print('Playing on %s: %s' % (name, os.path.basename(path)))
    print('Ctrl+C to stop serving.\n')
    serve(path, mime, args.port)


if __name__ == '__main__':
    main()
