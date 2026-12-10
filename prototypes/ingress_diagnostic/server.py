"""Standalone ingress diagnostic. Never imports MigraMind or opens a database."""
import hashlib
import hmac
import ipaddress
import json
import os
import re
import secrets
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit

BODY = b'Ingress diagnostic is running.\n'
MAX_OBSERVATIONS = 24
SPOOF_IP = '203.0.113.42'
SPOOF_HOST = 'spoof.invalid'
SPOOF_ORIGIN = 'https://spoof.invalid'


def settings(env):
    token = env.get('DIAG_PROBE_TOKEN', '')
    host = env.get('DIAG_EXPECTED_HOST', '')
    origin = env.get('DIAG_EXPECTED_ORIGIN', '')
    try:
        port = int(env.get('PORT', ''))
        parsed = urlsplit(origin)
        valid_host = bool(re.fullmatch(r'[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?', host)) and '..' not in host and len(host) <= 253
        valid_origin = (parsed.scheme == 'https' and parsed.hostname and not parsed.username and
                        not parsed.password and not parsed.path and not parsed.query and not parsed.fragment and
                        origin == parsed.geturl() and parsed.port in (None, 443))
        if not (1024 <= port <= 65535 and re.fullmatch(r'[A-Za-z0-9_-]{32,256}', token) and valid_host and valid_origin):
            raise ValueError()
    except (TypeError, ValueError):
        raise ValueError('Diagnostic configuration invalid') from None
    return port, token, host, origin


def classify(peer, headers, expected_host, expected_origin, key):
    # Header values influence only bounded classifications, never application trust.
    try:
        address = ipaddress.ip_address(peer)
        category = 'loopback' if address.is_loopback else 'private' if address.is_private else 'global' if address.is_global else 'other'
        identity = hmac.new(key, str(address).encode('ascii'), hashlib.sha256).hexdigest()[:16]
    except ValueError:
        category, identity = 'invalid', 'invalid'
    def match(value, expected, spoof):
        return 'absent' if not value else 'expected' if value == expected else 'spoof_marker' if value == spoof else 'other'
    forwarded_proto = headers.get('X-Forwarded-Proto', '')
    forwarded_for = headers.get('X-Forwarded-For', '')
    return {
        'peer_class': category, 'peer_digest': identity, 'transport_scheme': 'http',
        'host': match(headers.get('Host', ''), expected_host, SPOOF_HOST),
        'origin': match(headers.get('Origin', ''), expected_origin, SPOOF_ORIGIN),
        'forwarded_host': match(headers.get('X-Forwarded-Host', ''), expected_host, SPOOF_HOST),
        'forwarded': 'absent' if not headers.get('Forwarded', '') else 'spoof_marker_present' if SPOOF_IP in headers.get('Forwarded', '') else 'present',
        'forwarded_proto': 'absent' if not forwarded_proto else forwarded_proto if forwarded_proto in ('http','https') else 'other',
        'forwarded_for': 'absent' if not forwarded_for else 'spoof_marker_present' if SPOOF_IP in [v.strip() for v in forwarded_for.split(',')] else 'present',
    }


class Observer:
    def __init__(self, token, host, origin, emit=print):
        self.token, self.host, self.origin, self.emit = token, host, origin, emit
        self.key = secrets.token_bytes(32)
        self.lock = threading.Lock()
        self.count = 0

    def observe(self, peer, headers):
        token = headers.get('X-Diag-Token', '')
        probe = headers.get('X-Diag-Probe', '')
        if probe not in ('control', 'spoof', 'rewrite') or not hmac.compare_digest(token.encode('utf-8'), self.token.encode('utf-8')):
            return
        with self.lock:
            if self.count >= MAX_OBSERVATIONS: return
            self.count += 1
            record = classify(peer, headers, self.host, self.origin, self.key)
            record['probe'] = probe
            self.emit(json.dumps(record, sort_keys=True), flush=True)


class DiagnosticHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args): pass

    def send_error(self, code, message=None, explain=None):
        self.respond(405, False)

    def respond(self, status=200, include_body=True):
        self.send_response_only(status)
        self.send_header('Content-Type', 'text/plain; charset=utf-8')
        self.send_header('Cache-Control', 'no-store, private')
        self.send_header('Pragma', 'no-cache')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Length', str(len(BODY)))
        self.end_headers()
        if include_body: self.wfile.write(BODY)

    def do_GET(self):
        self.server.observer.observe(self.client_address[0], self.headers)
        self.respond()

    def do_HEAD(self): self.respond(include_body=False)
    def do_POST(self): self.respond(405)
    do_PUT = do_PATCH = do_DELETE = do_OPTIONS = do_POST


class DiagnosticServer(HTTPServer):
    def get_request(self):
        connection, address = super().get_request()
        connection.settimeout(5)
        return connection, address

    def handle_error(self, request, client_address): pass


def main():
    try: port, token, host, origin = settings(os.environ)
    except ValueError: raise SystemExit('Diagnostic configuration invalid') from None
    server = DiagnosticServer(('0.0.0.0', port), DiagnosticHandler)
    server.observer = Observer(token, host, origin)
    try: server.serve_forever()
    finally: server.server_close()


if __name__ == '__main__': main()
