"""Pembaca REST API OJS 3.4. Hanya memakai GET, jadi data di OJS tidak pernah berubah.

Bentuk jawabannya dicocokkan dengan kode sumber pkp-lib cabang stable-3_4_0:
api/v1/submissions/PKPSubmissionHandler.php dan schemas/publication.json.
"""

from urllib.parse import urlsplit

import requests

STAGE_COPYEDITING, STAGE_PRODUCTION = 4, 5
STATUS_QUEUED = 1
PAGE_SIZE = 50
TIMEOUT = 20


class OjsError(Exception):
    """Pesannya aman ditampilkan ke pengguna dan tidak pernah berisi token."""


class OjsClient:
    def __init__(self, url, token):
        parts = urlsplit(url or "")
        # Token dikirim di setiap permintaan, jadi tanpa HTTPS hanya boleh ke komputer sendiri
        if not parts.hostname or parts.scheme not in ("http", "https") or (parts.scheme == "http" and parts.hostname not in ("localhost", "127.0.0.1")):
            raise OjsError("url")
        self.base = f"{url.rstrip('/')}/api/v1"
        self.token = token

    def _get(self, path, **params):
        try:
            # Pengalihan tidak diikuti, supaya token tidak terkirim ke alamat lain
            response = requests.get(
                f"{self.base}/{path}",
                params=params,
                headers={"Authorization": f"Bearer {self.token}", "Accept": "application/json"},
                timeout=TIMEOUT,
                allow_redirects=False,
            )
        except requests.RequestException as error:
            raise OjsError("offline") from error
        if response.status_code in (401, 403):
            raise OjsError("token")
        if response.status_code != 200:
            raise OjsError("answer")
        try:
            return response.json()
        except ValueError as error:
            raise OjsError("answer") from error

    def accepted_submissions(self):
        """Naskah yang masih berjalan di tahap penyuntingan atau produksi, halaman demi halaman."""
        offset = 0
        while True:
            answer = self._get("submissions", stageIds=f"{STAGE_COPYEDITING},{STAGE_PRODUCTION}", status=STATUS_QUEUED, count=PAGE_SIZE, offset=offset)
            items = answer.get("items") or []
            yield from items
            offset += len(items)
            if not items or offset >= int(answer.get("itemsMax") or 0):
                return

    def publication(self, submission):
        """Rincian penulis dan abstrak tidak ada di daftar, jadi diambil per naskah."""
        return self._get(f"submissions/{int(submission['id'])}/publications/{int(submission['currentPublicationId'])}")


def localized(value, locale):
    """Isian OJS berbentuk {'id': '...', 'en': '...'}. Pilih bahasa naskah, lalu bahasa lain yang terisi."""
    if not isinstance(value, dict):
        return value or ""
    return value.get(locale) or next((text for text in value.values() if text), "")
