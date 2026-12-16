"""Mock server tiêm lỗi cho LAB-00-03. Chỉ dùng thư viện chuẩn, chỉ nghe trên 127.0.0.1.

GET /data   -> 200 hoặc lỗi ngẫu nhiên (500, 429, treo)
GET /stream -> SSE; một phần bị cắt trước [DONE]
"""

import argparse
import random
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def make_server(port: int = 8765, rate: float = 0.3, hang_s: float = 2.0, seed: int = 0):
    rng = random.Random(seed)

    class Handler(BaseHTTPRequestHandler):
        def _send(self, status, body=b"", headers=()):
            self.send_response(status)
            for name, value in headers:
                self.send_header(name, value)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            fault = rng.choice(["500", "429", "hang"]) if rng.random() < rate else None
            try:
                if self.path == "/stream":
                    self.send_response(200)
                    self.send_header("Content-Type", "text/event-stream")
                    self.end_headers()
                    self.wfile.write(b"data: a\n\ndata: b\n\n")
                    if not fault:
                        self.wfile.write(b"data: [DONE]\n\n")
                elif fault == "500":
                    self._send(500)
                elif fault == "429":
                    self._send(429, headers=[("Retry-After", "1")])
                else:
                    if fault == "hang":
                        time.sleep(hang_s)
                    self._send(200, b'{"ok": true}')
            except (BrokenPipeError, ConnectionError):
                pass  # client đã bỏ cuộc vì timeout

        def log_message(self, format, *args):
            pass

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--rate", type=float, default=0.3)
    parser.add_argument("--hang", type=float, default=2.0)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    print(f"fault server: http://127.0.0.1:{args.port} (rate={args.rate})")
    make_server(args.port, args.rate, args.hang, args.seed).serve_forever()
