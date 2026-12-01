#!/usr/bin/env python3
"""Construct Sandbox room signaling + static game server (Python 3 standard library)."""
import argparse
import json
import re
import secrets
import string
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

GAME = Path(__file__).resolve().with_name('Construct_Sandbox_Workshop.html')
TTL = 300
ROOMS = {}
LOCK = threading.Lock()
ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ'
MAX_BODY = 350_000

class Handler(BaseHTTPRequestHandler):
    def respond(self, status, data, content_type='application/json; charset=utf-8'):
        if isinstance(data, dict):
            data = json.dumps(data, separators=(',', ':')).encode()
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        try:
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def do_GET(self):
        path = urlsplit(self.path).path
        if path in ('/', '/' + GAME.name):
            try:
                self.respond(200, GAME.read_bytes(), 'text/html; charset=utf-8')
            except OSError:
                self.respond(404, {'ok': False, 'error': 'Put the Workshop HTML next to this server.'})
        else:
            self.respond(404, {'ok': False, 'error': 'Not found'})

    def do_POST(self):
        prefix = '/__construct_room/'
        if not self.path.startswith(prefix):
            return self.respond(404, {'ok': False, 'error': 'Not found'})
        # Reject cross-origin browser requests. The game and signaling share one origin.
        origin = self.headers.get('Origin')
        if origin and urlsplit(origin).netloc != self.headers.get('Host'):
            return self.respond(403, {'ok': False, 'error': 'Use the same server origin.'})
        if self.headers.get_content_type() != 'application/json':
            return self.respond(415, {'ok': False, 'error': 'JSON required'})
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= MAX_BODY:
                raise ValueError()
            self.connection.settimeout(10)
            data = json.loads(self.rfile.read(size))
            if not isinstance(data, dict):
                raise ValueError()
        except (ValueError, OSError):
            return self.respond(400, {'ok': False, 'error': 'Invalid request'})
        with LOCK:
            status, response = self.dispatch(self.path[len(prefix):], data)
        self.respond(status, response)

    @staticmethod
    def dispatch(action, data):
        now = time.monotonic()
        for code in list(ROOMS):
            if ROOMS[code]['expires'] <= now:
                del ROOMS[code]
        def fail(msg, status=400):
            return status, {'ok': False, 'error': msg}
        def ok(**kwargs):
            return 200, {'ok': True, **kwargs}
        def valid_signal(s):
            return isinstance(s, str) and 20 <= len(s) <= 300000 and re.fullmatch(r'[A-Za-z0-9+/=]+', s) is not None
        if action == 'create':
            if not valid_signal(data.get('offer')):
                return fail('Invalid WebRTC offer')
            if len(ROOMS) >= 100:
                return fail('Room server full; retry in a few minutes', 503)
            while True:
                code = ''.join(secrets.choice(ALPHABET) for _ in range(10))
                if code not in ROOMS:
                    break
            token = secrets.token_urlsafe(24)
            ROOMS[code] = {'offer': data['offer'], 'host': token, 'guest': None, 'answer': None, 'expires': now + TTL}
            return ok(code=code, token=token)
        code = data.get('code')
        if not isinstance(code, str) or not re.fullmatch(r'[A-Z]{10}', code):
            return fail('Enter a ten-letter code')
        room = ROOMS.get(code)
        if room is None:
            return fail('Room not found or expired. Ask the host for a new code.', 404)
        token = data.get('token')
        if action == 'join':
            if room['guest'] is not None:
                return fail('Room already has a guest. Create a fresh room if needed.', 409)
            room['guest'] = secrets.token_urlsafe(24)
            return ok(offer=room['offer'], token=room['guest'])
        if action == 'answer':
            if not isinstance(token, str) or not room['guest'] or not secrets.compare_digest(token, room['guest']):
                return fail('Invalid guest token', 403)
            if not valid_signal(data.get('answer')):
                return fail('Invalid WebRTC answer')
            if room['answer'] is not None:
                return fail('Answer already submitted', 409)
            room['answer'] = data['answer']
            return ok()
        if action == 'poll':
            if not isinstance(token, str) or not secrets.compare_digest(token, room['host']):
                return fail('Invalid host token', 403)
            return ok(answer=room['answer'])
        return fail('Unknown action', 404)

    def log_message(self, fmt, *args):
        # No room codes, signaling payloads or API keys in logs.
        pass

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bind', default='127.0.0.1', help='Use 0.0.0.0 for trusted LAN access')
    parser.add_argument('--port', default=8000, type=int)
    args = parser.parse_args()
    if not GAME.is_file():
        parser.error('Put ' + GAME.name + ' in the same folder as this script.')
    server = ThreadingHTTPServer((args.bind, args.port), Handler)
    print(f'Construct Sandbox: http://127.0.0.1:{args.port}/', flush=True)
    print('Room signaling ready. Both players must use this same server. Ctrl+C to stop.', flush=True)
    if args.bind != '127.0.0.1':
        print('LAN mode: use the host LAN IP on the guest device. Only expose on a trusted network.', flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
