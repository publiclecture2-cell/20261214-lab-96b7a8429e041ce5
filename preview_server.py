import json
from datetime import datetime, timezone
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from time import sleep
from urllib.parse import urlsplit

from incident_news import collect

ROOT = Path(__file__).resolve().parent
REFRESH_SECONDS = 1800
feed = {'status': 'loading', 'items': [], 'updatedAt': None}


def refresh_news():
    global feed
    while True:
        try:
            items, partial = collect()
            feed = {'status': 'partial' if partial else 'ready', 'items': items,
                    'updatedAt': datetime.now(timezone.utc).isoformat()}
            print(f'네이버 뉴스 수집 완료: {len(items)}건', flush=True)
        except (OSError, ValueError, RuntimeError) as error:
            feed = {**feed, 'status': 'error'}
            print(f'네이버 뉴스 수집 실패: {error}', flush=True)
        sleep(REFRESH_SECONDS)


class Preview(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT), **kwargs)

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == '/incident-feed.json':
            data = json.dumps(feed, ensure_ascii=False).encode()
            self.send_response(200)
            self.send_header('Content-Type', 'application/json; charset=utf-8')
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(data)
        elif path in {'/', '/index.html', '/style.css', '/series.js', '/videos.js', '/incidents.js'} or (
            path.startswith('/assets/') and Path(self.translate_path(path)).parent == ROOT / 'assets'
        ):
            super().do_GET()
        else:
            self.send_error(404)


if __name__ == '__main__':
    with ThreadingHTTPServer(('0.0.0.0', 8080), Preview) as server:
        Thread(target=refresh_news, daemon=True).start()
        server.serve_forever()
