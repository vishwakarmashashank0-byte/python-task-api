"""Advanced Python Task API - learning project (currently learning backend development).
Stdlib only: JWT (HS256) concept, validation, pagination/search, error handling.
Run: python app.py  -> http://localhost:8000/health
Demo login: demo@example.com / demo1234
"""
import base64, hashlib, hmac, json, os, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

SECRET = os.environ.get('JWT_SECRET', 'dev-secret-change-me')
TASKS = [
    {'id': 1, 'title': 'Learn Python backend', 'done': False, 'priority': 'high'},
    {'id': 2, 'title': 'Practice JWT auth', 'done': False, 'priority': 'medium'},
]
NEXT_ID = 3

def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b'=').decode()

def sign_jwt(payload):
    head = b64(json.dumps({'alg': 'HS256', 'typ': 'JWT'}).encode())
    body = b64(json.dumps({**payload, 'exp': int(time.time()) + 3600}).encode())
    sig = b64(hmac.new(SECRET.encode(), f'{head}.{body}'.encode(), hashlib.sha256).digest())
    return f'{head}.{body}.{sig}'

def verify_jwt(token):
    try:
        head, body, sig = token.split('.')
        expected = b64(hmac.new(SECRET.encode(), f'{head}.{body}'.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, expected):
            return None
        payload = json.loads(base64.urlsafe_b64decode(body + '=='))
        return payload if payload.get('exp', 0) > time.time() else None
    except Exception:
        return None

def validate_task(data, partial=False):
    errors = []
    if not partial or 'title' in data:
        title = data.get('title')
        if not isinstance(title, str) or not 3 <= len(title.strip()) <= 100:
            errors.append('title must be 3-100 characters')
    if 'done' in data and not isinstance(data['done'], bool):
        errors.append('done must be a boolean')
    if 'priority' in data and data['priority'] not in ('low', 'medium', 'high'):
        errors.append('priority must be low, medium or high')
    return errors

class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, obj):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization')
        self.send_header('Access-Control-Allow-Methods', 'GET,POST,PUT,DELETE,OPTIONS')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def error(self, status, code, message, details=None):
        self.send_json(status, {'error': {'code': code, 'message': message, 'details': details}})

    def body_json(self):
        length = int(self.headers.get('Content-Length') or 0)
        try:
            return json.loads(self.rfile.read(length) or b'{}')
        except Exception:
            return None

    def require_auth(self):
        auth = self.headers.get('Authorization', '')
        user = verify_jwt(auth[7:]) if auth.startswith('Bearer ') else None
        if not user:
            self.error(401, 'UNAUTHORIZED', 'Valid Bearer JWT required')
        return user

    def do_OPTIONS(self):
        self.send_json(204, {})

    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        if parsed.path == '/health':
            return self.send_json(200, {'status': 'UP', 'service': 'python-task-api'})
        if parsed.path == '/api/tasks':
            q = qs.get('q', [''])[0].lower()
            done = qs.get('done', [None])[0]
            page = max(1, int(qs.get('page', ['1'])[0] or 1))
            limit = min(50, max(1, int(qs.get('limit', ['10'])[0] or 10)))
            items = [t for t in TASKS if q in t['title'].lower()]
            if done is not None:
                items = [t for t in items if str(t['done']).lower() == done]
            total = len(items)
            start = (page - 1) * limit
            return self.send_json(200, {'data': items[start:start + limit],
                'pagination': {'page': page, 'limit': limit, 'total': total,
                               'pages': max(1, (total + limit - 1) // limit)}})
        if parsed.path.startswith('/api/tasks/'):
            task = next((t for t in TASKS if str(t['id']) == parsed.path.split('/')[-1]), None)
            return self.send_json(200, task) if task else self.error(404, 'NOT_FOUND', 'Task not found')
        self.error(404, 'NOT_FOUND', 'Route not found')

    def do_POST(self):
        global NEXT_ID
        data = self.body_json()
        if data is None:
            return self.error(400, 'BAD_JSON', 'Invalid JSON body')
        if self.path == '/api/auth/login':
            if data.get('email') == 'demo@example.com' and data.get('password') == 'demo1234':
                return self.send_json(200, {'token': sign_jwt({'sub': data['email'], 'role': 'learner'})})
            return self.error(401, 'INVALID_CREDENTIALS', 'Invalid email or password')
        if self.path == '/api/tasks':
            if not self.require_auth():
                return
            errors = validate_task(data)
            if errors:
                return self.error(422, 'VALIDATION_ERROR', 'Validation failed', errors)
            task = {'id': NEXT_ID, 'title': data['title'].strip(),
                    'done': data.get('done', False), 'priority': data.get('priority', 'medium')}
            NEXT_ID += 1
            TASKS.append(task)
            return self.send_json(201, task)
        self.error(404, 'NOT_FOUND', 'Route not found')

    def do_PUT(self):
        if not self.require_auth():
            return
        data = self.body_json() or {}
        errors = validate_task(data, partial=True)
        if errors:
            return self.error(422, 'VALIDATION_ERROR', 'Validation failed', errors)
        task = next((t for t in TASKS if str(t['id']) == self.path.split('/')[-1]), None)
        if not task:
            return self.error(404, 'NOT_FOUND', 'Task not found')
        for key in ('title', 'done', 'priority'):
            if key in data:
                task[key] = data[key].strip() if key == 'title' else data[key]
        self.send_json(200, task)

    def do_DELETE(self):
        if not self.require_auth():
            return
        task = next((t for t in TASKS if str(t['id']) == self.path.split('/')[-1]), None)
        if not task:
            return self.error(404, 'NOT_FOUND', 'Task not found')
        TASKS.remove(task)
        self.send_json(200, {'deleted': True, 'id': task['id']})

    def log_message(self, *args):
        pass

if __name__ == '__main__':
    port = int(os.environ.get('PORT', '8000'))
    print(f'Python Task API on http://localhost:{port}')
    ThreadingHTTPServer(('0.0.0.0', port), Handler).serve_forever()
