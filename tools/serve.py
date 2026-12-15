"""本機預覽用：在 http://localhost:8000 提供 web/，並要求瀏覽器每次都抓新檔，不用快取。"""
import functools
import http.server
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"


class NoCache(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    handler = functools.partial(NoCache, directory=str(WEB))
    print("http://localhost:8000/index.html  （按 Ctrl+C 停止）")
    http.server.ThreadingHTTPServer(("", 8000), handler).serve_forever()
