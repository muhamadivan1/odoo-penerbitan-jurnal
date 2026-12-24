"""Server OJS tiruan untuk mencoba sinkron tanpa OJS sungguhan. Jalankan: python scripts/ojs_tiruan.py

Lalu isi di formulir jurnal, tab OJS:
    Alamat OJS : http://localhost:8099/index.php/jti
    Kunci API  : kunci-contoh
"""

import json
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

KEY, BASE = "kunci-contoh", "/index.php/jti/api/v1"
ARTICLES = {
    901: ("Pencarian Koleksi Perpustakaan dengan Kata Kunci Lokal", "Sinta Purnama", "sinta.purnama"),
    902: ("Pengukuran Waktu Muat Situs Sekolah di Jaringan Lambat", "Dodi Kurniawan", "dodi.kurniawan"),
}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if self.headers.get("Authorization") != f"Bearer {KEY}":
            return self.answer(401, {"error": "api.401.unauthorized"})
        if url.path == f"{BASE}/submissions":
            offset = int(parse_qs(url.query).get("offset", ["0"])[0])
            items = [
                {
                    "id": number,
                    "currentPublicationId": number * 10,
                    "locale": "id",
                    "urlWorkflow": f"http://localhost:8099/index.php/jti/workflow/access/{number}",
                }
                for number in ARTICLES
            ]
            return self.answer(200, {"items": items[offset:], "itemsMax": len(items)})
        match = re.fullmatch(rf"{BASE}/submissions/(\d+)/publications/\d+", url.path)
        if match and int(match[1]) in ARTICLES:
            title, name, email = ARTICLES[int(match[1])]
            author = {"id": 1, "fullName": name, "email": f"{email}@penulis.example.com", "affiliation": {"id": "Universitas Arunika"}}
            return self.answer(
                200,
                {
                    "locale": "id",
                    "fullTitle": {"id": title},
                    "abstract": {"id": "<p>Naskah contoh dengan isi <em>fiktif</em>.</p>"},
                    "keywords": {"id": ["contoh", "fiktif"]},
                    "primaryContactId": 1,
                    "authors": [author],
                },
            )
        return self.answer(404, {"error": "api.404.endpointNotFound"})

    def answer(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    print("OJS tiruan berjalan di http://localhost:8099/index.php/jti")
    HTTPServer(("127.0.0.1", 8099), Handler).serve_forever()
