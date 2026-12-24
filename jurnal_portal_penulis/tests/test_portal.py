from odoo.exceptions import AccessError
from odoo.http import Request
from odoo.tests import HttpCase, tagged

from odoo.addons.jurnal_produksi.tests.common import ProductionCommon
from odoo.addons.mail.tests.common import mail_new_test_user


@tagged("post_install", "-at_install")
class TestAuthorPortal(ProductionCommon, HttpCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.portal = mail_new_test_user(cls.env, login="t_author", groups="base.group_portal", company_id=cls.company.id)
        cls.stranger = mail_new_test_user(cls.env, login="t_stranger", groups="base.group_portal", company_id=cls.company.id)
        cls.galley = cls._to_proof()
        cls.token = cls.galley.access_token
        cls.url = f"/my/proofs/{cls.galley.id}"

    def _marks(self, token=None, **params):
        answer = self.url_open(
            f"{self.url}/marks", json={"jsonrpc": "2.0", "method": "call", "params": {"access_token": token if token is not None else self.token, **params}}
        ).json()
        return answer.get("result", answer.get("error"))

    def _answer(self, decision, token=None, csrf=True, **data):
        body = {"decision": decision, "access_token": token if token is not None else self.token, **data}
        if csrf:
            body["csrf_token"] = Request.csrf_token(self)
        return self.url_open(f"{self.url}/answer", data=body)

    def test_link_from_the_email(self):
        self.authenticate(None, None)
        page = self.url_open(f"{self.url}?access_token={self.token}")
        self.assertIn("o_author_proof", page.text)
        pdf = self.url_open(f"{self.url}/pdf?access_token={self.token}")
        self.assertTrue(pdf.content.startswith(b"%PDF"))

    def test_wrong_link(self):
        self.authenticate(None, None)
        for token in ("", "salah"):
            with self.subTest(token=token):
                self.assertNotIn("o_author_proof", self.url_open(f"{self.url}?access_token={token}").text)
                self.assertEqual(self.url_open(f"{self.url}/pdf?access_token={token}").status_code, 404)
                self.assertIn("data", self._marks(token=token))
                self._answer("approve", token=token)
        self.assertEqual(self.galley.state, "sent")

    def test_marks(self):
        self.authenticate(None, None)
        marks = self._marks(add={"page": 2, "x": 0.25, "y": 0.5, "body": " Tabel terpotong "})
        self.assertEqual([(m["page"], m["x"], m["body"]) for m in marks], [(2, 0.25, "Tabel terpotong")])
        self.assertEqual(self.galley.mark_ids.partner_id, self.author)
        self.assertEqual(self._marks(remove=marks[0]["id"]), [])

    def test_bad_marks(self):
        self.authenticate(None, None)
        for mark in (
            {"page": 99, "x": 0, "y": 0, "body": "a"},
            {"page": 1, "x": 2, "y": 0, "body": "a"},
            {"page": 1, "x": 0, "y": 0, "body": " "},
            {"body": "a"},
        ):
            with self.subTest(mark=mark):
                self.assertIn("data", self._marks(add=mark))
        self.assertFalse(self.galley.mark_ids)

    def test_marks_of_another_proof(self):
        other = self._to_proof()
        mark = self.env["jurnal.mark"].create({"galley_id": other.id, "page": 1, "x": 0, "y": 0, "body": "Punya orang lain"})
        self.authenticate(None, None)
        self._marks(remove=mark.id)
        self.assertTrue(mark.exists())

    def test_script_in_a_correction_stays_text(self):
        """Isi koreksi tidak pernah ditulis ke halaman sebagai HTML."""
        self.authenticate(None, None)
        self._marks(add={"page": 1, "x": 0.1, "y": 0.1, "body": "<img src=x onerror=alert(1)>"})
        self.assertNotIn("<img src=x", self.url_open(f"{self.url}?access_token={self.token}").text)

    def test_approve(self):
        self.authenticate(None, None)
        self._answer("approve")
        self.assertEqual((self.galley.state, self.galley.article_id.stage, self.galley.answered_by_id), ("approved", "ready", self.author))
        self.assertIn("data", self._marks(add={"page": 1, "x": 0, "y": 0, "body": "Terlambat"}))

    def test_send_corrections(self):
        self.authenticate(None, None)
        self.assertIn("alert-danger", self._answer("corrections").text)
        self._marks(add={"page": 1, "x": 0.1, "y": 0.1, "body": "Salah ketik"})
        self._answer("corrections", note="Selebihnya bagus")
        self.assertEqual((self.galley.state, self.galley.article_id.stage, self.galley.answer_note), ("corrections", "layout", "Selebihnya bagus"))

    def test_csrf(self):
        self.authenticate(None, None)
        self.assertEqual(self._answer("approve", csrf=False).status_code, 400)
        self.assertEqual(self.galley.state, "sent")

    def test_author_account(self):
        self.env["jurnal.article.author"].create({"article_id": self.galley.article_id.id, "partner_id": self.portal.partner_id.id})
        self.authenticate("t_author", "t_author")
        page = self.url_open("/my/articles").text
        self.assertIn(self.galley.article_id.code, page)
        self.assertIn(f"/my/proofs/{self.galley.id}", page)
        self.assertIn("o_author_proof", self.url_open(self.url).text)

    def test_other_accounts(self):
        self.authenticate("t_stranger", "t_stranger")
        self.assertNotIn(self.galley.article_id.code, self.url_open("/my/articles").text)
        self.assertNotIn("o_author_proof", self.url_open(self.url).text)
        with self.assertRaises(AccessError):
            self.galley.with_user(self.stranger).read(["state"])

    def test_draft_is_hidden(self):
        article = self._to_layout()
        draft = self._upload(article)
        draft._portal_ensure_token()
        self.authenticate(None, None)
        self.assertNotIn("o_author_proof", self.url_open(f"/my/proofs/{draft.id}?access_token={draft.access_token}").text)

    def test_javascript_texts_are_translated(self):
        self.assertIn("jurnal_portal_penulis", self.env["ir.http"]._get_translation_frontend_modules_name())

    def test_click_on_the_page(self):
        """Penulis mengeklik halaman, menulis koreksi, dan tandanya muncul."""
        self.browser_js(
            f"{self.url}?access_token={self.token}",
            """
            const wait = (check) => new Promise((resolve) => {
                const timer = setInterval(() => {
                    const found = check();
                    if (found) { clearInterval(timer); resolve(found); }
                }, 100);
            });
            (async () => {
                await wait(() => document.querySelector(".o_can_mark canvas")?.height > 200);
                const page = document.querySelector(".o_proof_page");
                const box = page.getBoundingClientRect();
                page.dispatchEvent(new MouseEvent("click", { bubbles: true, clientX: box.left + box.width * 0.25, clientY: box.top + box.height * 0.5 }));
                (await wait(() => document.querySelector(".o_mark_form textarea"))).value = "Gambar terbalik";
                document.querySelector(".o_mark_form .btn-primary").click();
                await wait(() => document.querySelector(".o_pin"));
                // Gaya halaman ikut diperiksa, karena galat SCSS tidak menggagalkan halaman, hanya membuatnya polos
                const styled = getComputedStyle(document.querySelector(".o_pin")).position === "absolute";
                if (styled && document.querySelector(".o_approve").classList.contains("d-none")) { console.log("test successful"); }
            })();
            """,
            login=None,
            timeout=60,
        )
        mark = self.galley.mark_ids
        self.assertEqual(mark.body, "Gambar terbalik")
        self.assertAlmostEqual(mark.x, 0.25, 2)
        self.assertAlmostEqual(mark.y, 0.5, 2)
