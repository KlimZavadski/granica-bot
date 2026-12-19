#!/usr/bin/env python3
"""
Simple HTTP proxy server for busfor parser.
Run on VPS: python3 setup_python_proxy.py

Usage:
    python3 setup_python_proxy.py --port 3128 --user myuser --password mypass

Or set environment variables:
    PROXY_USER=myuser PROXY_PASS=mypass python3 setup_python_proxy.py
"""

import argparse
import base64
import logging
import os
import select
import socket
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer
from socketserver import ThreadingMixIn
from urllib.parse import urlparse

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ProxyHandler(BaseHTTPRequestHandler):
    """HTTP proxy handler with authentication."""

    username = None
    password = None

    def do_CONNECT(self):
        """Handle CONNECT method for HTTPS tunneling."""
        if not self._authenticate():
            return

        try:
            # Parse target (format: hostname:port)
            target = self.path
            if ':' in target:
                host, port = target.split(':', 1)
                port = int(port)
            else:
                host = target
                port = 443

            logger.info(f"CONNECT {host}:{port}")

            # Create socket connection to target
            try:
                target_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                target_sock.settimeout(30)
                target_sock.connect((host, port))

                # Send 200 Connection established
                self.send_response(200, 'Connection established')
                self.send_header('Proxy-Agent', 'Python-Proxy/1.0')
                self.end_headers()

                # Tunnel data between client and target
                client_sock = self.connection

                while True:
                    r, w, e = select.select([client_sock, target_sock], [], [], 1)
                    if not r:
                        continue

                    if client_sock in r:
                        data = client_sock.recv(8192)
                        if not data:
                            break
                        target_sock.sendall(data)

                    if target_sock in r:
                        data = target_sock.recv(8192)
                        if not data:
                            break
                        client_sock.sendall(data)

            except socket.error as e:
                logger.error(f"Socket error: {e}")
                self.send_error(502, f"Connection failed: {e}")
            finally:
                try:
                    target_sock.close()
                except:
                    pass

        except Exception as e:
            logger.error(f"CONNECT error: {e}")
            self.send_error(500, str(e))

    def do_GET(self):
        """Handle GET requests."""
        if not self._authenticate():
            return

        try:
            # Parse target URL
            url = self.path
            if not url.startswith('http'):
                # Extract from Host header
                host = self.headers.get('Host', '')
                url = f"http://{host}{url}"

            parsed = urlparse(url)
            target_host = parsed.hostname
            target_port = parsed.port or 80

            # Forward request
            import urllib.request

            req = urllib.request.Request(url)
            for header, value in self.headers.items():
                if header.lower() not in ['host', 'connection', 'proxy-authorization']:
                    req.add_header(header, value)

            try:
                with urllib.request.urlopen(req, timeout=30) as response:
                    # Send response
                    self.send_response(response.status)
                    for header, value in response.headers.items():
                        self.send_header(header, value)
                    self.end_headers()
                    self.wfile.write(response.read())
            except Exception as e:
                logger.error(f"Error forwarding request: {e}")
                self.send_error(502, f"Proxy error: {e}")

        except Exception as e:
            logger.error(f"Error: {e}")
            self.send_error(500, str(e))

    def do_POST(self):
        """Handle POST requests."""
        self.do_GET()

    def _authenticate(self):
        """Check authentication."""
        if not self.username or not self.password:
            return True  # No auth required

        auth_header = self.headers.get('Proxy-Authorization', '')
        if not auth_header.startswith('Basic '):
            self.send_response(407)
            self.send_header('Proxy-Authenticate', 'Basic realm="Proxy"')
            self.end_headers()
            return False

        try:
            encoded = auth_header.split(' ', 1)[1]
            decoded = base64.b64decode(encoded).decode('utf-8')
            user, pwd = decoded.split(':', 1)

            if user == self.username and pwd == self.password:
                return True
        except Exception:
            pass

        self.send_response(407)
        self.send_header('Proxy-Authenticate', 'Basic realm="Proxy"')
        self.end_headers()
        return False

    def log_message(self, format, *args):
        """Override to use our logger."""
        logger.info(f"{self.address_string()} - {format % args}")


class ThreadingHTTPServer(ThreadingMixIn, HTTPServer):
    """Threading HTTP server."""
    daemon_threads = True


def main():
    parser = argparse.ArgumentParser(description='Simple HTTP proxy server')
    parser.add_argument('--port', type=int, default=3128, help='Proxy port (default: 3128)')
    parser.add_argument('--host', default='0.0.0.0', help='Bind host (default: 0.0.0.0)')
    parser.add_argument('--user', default=os.getenv('PROXY_USER'), help='Username (or PROXY_USER env)')
    parser.add_argument('--password', default=os.getenv('PROXY_PASS'), help='Password (or PROXY_PASS env)')

    args = parser.parse_args()

    if args.user and args.password:
        ProxyHandler.username = args.user
        ProxyHandler.password = args.password
        logger.info(f"Authentication enabled: user={args.user}")
    else:
        logger.warning("No authentication configured! Use --user and --password")

    server = ThreadingHTTPServer((args.host, args.port), ProxyHandler)
    logger.info(f"Proxy server starting on {args.host}:{args.port}")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down...")
        server.shutdown()


if __name__ == '__main__':
    main()
