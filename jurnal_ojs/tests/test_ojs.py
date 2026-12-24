from unittest.mock import patch

import requests

from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged
from odoo.tools import mute_logger

from odoo.addons.jurnal_base.tests.common import JournalCommon

from ..tools.ojs_client import OjsClient, OjsError, localized

URL = "https://jurnal.example.ac.id/index.php/tes"


class FakeResponse:
    def __init__(self, data, status=200):
        self.data, self.status_code = data, status

    def json(self):
        if self.data is None:
            raise ValueError("bukan JSON")
        return self.data


class FakeOjs:
    """Menjawab seperti OJS 3.4: daftar bertahap lewat offset, dan rincian lewat alamat publikasi."""

    def __init__(self, count=1):
        self.calls = []
        self.titles = {number: f"Naskah OJS {number}" for number in range(1, count + 1)}

    def get(self, url, params=None, headers=None, timeout=None, allow_redirects=True):
        self.calls.append((url, params, headers, allow_redirects))
        if url.endswith("/submissions"):
            numbers = sorted(self.titles)[params["offset"] : params["offset"] + params["count"]]
            items = [{"id": n, "currentPublicationId": n * 10, "locale": "id", "urlWorkflow": f"{URL}/workflow/access/{n}"} for n in numbers]
            return FakeResponse({"items": items, "itemsMax": len(self.titles)})
        number = int(url.split("/submissions/")[1].split("/")[0])
        return FakeResponse(
            {
                "locale": "id",
                "fullTitle": {"id": self.titles[number], "en": "English title"},
                "abstract": {"id": "<p>Isi <b>abstrak</b></p>"},
                "keywords": {"id": ["satu", "dua"]},
                "primaryContactId": 2,
                "authors": [
                    {"id": 1, "fullName": "Budi", "email": "BUDI@example.com", "affiliation": {"id": "Kampus A"}},
                    {"id": 2, "fullName": "Rina dari OJS", "email": "rina@example.com", "affiliation": {"id": "Kampus B"}},
                ],
            }
        )


@tagged("post_install", "-at_install")
class TestOjs(JournalCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.journal.write({"ojs_url": URL, "ojs_token": "rahasia"})

    def _sync(self, fake):
        with patch.object(requests, "get", fake.get):
            return self.journal._ojs_sync()

    def _articles(self):
        return self.journal.article_ids.filtered("ojs_id").sorted("ojs_id")

    def test_import(self):
        fake = FakeOjs()
        self.assertEqual(self._sync(fake), (1, 0))
        article = self._articles()
        self.assertRecordValues(
            article,
            [{"name": "Naskah OJS 1", "abstract": "Isi abstrak", "keywords": "satu, dua", "stage": "accepted", "author_names": "Budi, Rina Kusuma Wardani"}],
        )
        # Kontak yang emailnya sama dipakai ulang, dan namanya di Odoo tidak ditimpa
        self.assertEqual(article.corresponding_id, self.author)
        self.assertTrue(self.journal.ojs_synced_on)

    def test_request(self):
        fake = FakeOjs()
        self._sync(fake)
        url, params, headers, redirects = fake.calls[0]
        self.assertEqual(url, f"{URL}/api/v1/submissions")
        self.assertEqual((params["stageIds"], params["status"]), ("4,5", 1))
        self.assertEqual(headers["Authorization"], "Bearer rahasia")
        self.assertFalse(redirects)

    def test_sync_twice(self):
        fake = FakeOjs(3)
        self._sync(fake)
        self.assertEqual(self._sync(fake), (0, 0))
        self.assertEqual(len(self._articles()), 3)

    def test_pages(self):
        fake = FakeOjs(120)
        self.assertEqual(self._sync(fake), (120, 0))
        self.assertEqual([call[1]["offset"] for call in fake.calls if call[0].endswith("/submissions")], [0, 50, 100])

    def test_title_changes(self):
        """Sebelum layout judul ikut berubah. Sesudahnya hanya dicatat, satu kali."""
        fake = FakeOjs()
        self._sync(fake)
        article = self._articles()
        fake.titles[1] = "Judul kedua"
        self.assertEqual(self._sync(fake), (0, 1))
        self.assertEqual(article.name, "Judul kedua")
        article.stage = "copyedit"
        article.stage = "layout"
        fake.titles[1] = "Judul ketiga"
        messages = len(article.message_ids)
        self._sync(fake)
        self._sync(fake)
        self.assertEqual(article.name, "Judul kedua")
        self.assertEqual(len(article.message_ids), messages + 1)
        self.assertIn("Judul ketiga", article.message_ids[0].body)

    def test_errors(self):
        for answer, text in (
            (FakeResponse({}, 401), "refused the API key"),
            (FakeResponse({}, 302), "could not be read"),
            (FakeResponse(None), "could not be read"),
            (requests.ConnectionError("rahasia"), "cannot be reached"),
        ):
            with (
                self.subTest(text=text),
                patch.object(requests, "get", side_effect=[answer]),
                self.assertRaisesRegex(UserError, text) as caught,
            ):
                self.journal.with_user(self.editor).action_ojs_sync()
            self.assertNotIn("rahasia", str(caught.exception))

    def test_token_needs_https(self):
        for url in ("http://jurnal.example.ac.id/index.php/tes", "ftp://x", "", "jurnal.example.ac.id"):
            with self.subTest(url=url), self.assertRaises(OjsError):
                OjsClient(url, "rahasia")
        OjsClient("http://localhost:8099/index.php/tes", "rahasia")

    def test_token_does_not_follow_a_new_address(self):
        self.journal.ojs_url = "https://lain.example.com/index.php/x"
        self.assertFalse(self.journal.ojs_token)

    def test_staff_cannot_read_the_token(self):
        with self.assertRaises(AccessError):
            self.journal.with_user(self.staff).read(["ojs_token"])
        with self.assertRaises(AccessError):
            self.journal.with_user(self.staff).action_ojs_sync()

    @mute_logger("odoo.addons.jurnal_ojs.models.jurnal_journal")
    def test_cron_continues_after_a_failure(self):
        good = self.env["jurnal.journal"].create({"name": "Kedua", "code": "DUA", "sequence": 99, "ojs_url": "https://dua.example.com", "ojs_token": "x"})
        fake = FakeOjs()

        def get(url, **kwargs):
            return FakeResponse({}, 403) if url.startswith(URL) else fake.get(url, **kwargs)

        with patch.object(requests, "get", get):
            self.env["jurnal.journal"]._cron_ojs_sync()
        self.assertEqual(len(good.article_ids), 1)
        self.assertIn("refused the API key", self.journal.message_ids[0].body)

    def test_localized(self):
        self.assertEqual(localized({"id": "", "en": "Title"}, "id"), "Title")
        self.assertEqual(localized("Teks", "id"), "Teks")
        self.assertEqual(localized({}, "id"), "")
