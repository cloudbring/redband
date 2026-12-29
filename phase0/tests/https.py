"""Private, one-process media store. Never install the test CA."""
import http.server
import os
import shutil
import ssl
import subprocess as sp
import tempfile
import threading
from pathlib import Path


class Media(http.server.BaseHTTPRequestHandler):
    stored = None

    def do_POST(self):
        assert self.path == '/media'
        Media.stored = self.rfile.read(int(self.headers['Content-Length']))
        self.send_response(200)
        self.send_header('Content-Length', '0')
        self.end_headers()

    def do_GET(self):
        assert self.path == '/media' and Media.stored
        self.send_response(200)
        self.send_header("Content-Length", str(len(Media.stored)))
        self.end_headers()

        self.wfile.write(Media.stored)


binary = Path('../native-probe').resolve()
image = Path('card.png').resolve()
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    shutil.copy(image, 'card.png')
    sp.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '1',
            '-subj', '/CN=localhost', '-addext', 'subjectAltName=IP:127.0.0.1',
            '-addext', 'extendedKeyUsage=serverAuth', '-keyout', 'key.pem', '-out', 'ca.pem'], check=True, stderr=sp.PIPE)
    sp.run(['openssl', 'x509', '-in', 'ca.pem', '-outform', 'der', '-out', 'ca.der'], check=True)
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain('ca.pem', 'key.pem')
    with http.server.HTTPServer(('127.0.0.1', 18443), Media) as server:
        server.socket = tls.wrap_socket(server.socket, server_side=True)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            sp.run([binary, 'https'], check=True, timeout=25)
            assert Media.stored == image.read_bytes()
        finally:
            server.shutdown()
