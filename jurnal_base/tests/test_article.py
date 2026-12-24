from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged

from ..models.jurnal_article import apa_name
from .common import JournalCommon


@tagged("post_install", "-at_install")
class TestArticle(JournalCommon):
    def test_new_article(self):
        article = self._new_article()
        self.assertRegex(article.code, r"^NAS-\d{4}$")
        self.assertEqual(article.corresponding_id, self.author)
        with self.assertRaisesRegex(UserError, "always starts as Accepted"):
            self._new_article(stage="ready")

    def test_corresponding_falls_back_to_first_author(self):
        second = self.env["res.partner"].create({"name": "Budi"})
        article = self._new_article(author_ids=[(0, 0, {"partner_id": second.id, "sequence": 1}), (0, 0, {"partner_id": self.author.id, "sequence": 2})])
        self.assertEqual(article.corresponding_id, second)
        self.assertEqual(article.author_names, "Budi, Rina Kusuma Wardani")

    def test_stages_cannot_be_skipped(self):
        article = self._new_article()
        for stage in ("layout", "proof", "ready", "published"):
            with self.subTest(stage=stage), self.assertRaisesRegex(UserError, "cannot go from"):
                article.stage = stage

    def test_withdraw_is_for_the_editor(self):
        article = self._new_article()
        with self.assertRaisesRegex(UserError, "Only the managing editor"):
            article.with_user(self.staff).action_withdraw()
        article.with_user(self.editor).action_withdraw()
        self.assertEqual(article.stage, "withdrawn")
        article.with_user(self.editor).action_restore()
        self.assertEqual(article.stage, "accepted")

    def test_staff_cannot_create_or_place_articles(self):
        article = self._new_article()
        with self.assertRaises(AccessError):
            self.env["jurnal.article"].with_user(self.staff).create({"name": "X", "journal_id": self.journal.id})
        with self.assertRaisesRegex(UserError, "content of an issue"):
            article.with_user(self.staff).issue_id = False
        with self.assertRaisesRegex(UserError, "content of an issue"):
            article.with_user(self.staff).position = 99

    def test_dragging_a_card_does_not_reorder_the_issue(self):
        """Papan Odoo menulis ulang kolom bernama "sequence" setelah kartu diseret, jadi nama itu tidak boleh dipakai."""
        self.assertNotIn("sequence", self.env["jurnal.article"]._fields)

    def test_issue_must_match_the_journal(self):
        other = self.env["jurnal.journal"].create({"name": "Lain", "code": "LAIN"})
        with self.assertRaisesRegex(UserError, "belongs to another journal"):
            self._new_article(journal_id=other.id)

    def test_doi(self):
        article = self._new_article()
        article.action_generate_doi()
        number = article.code.split("-")[1]
        self.assertEqual(article.doi, f"10.5555/tes.v3i1.{number}")
        for wrong in ("https://doi.org/10.5555/x", "10.55/x", "10.5555/"):
            with self.subTest(doi=wrong), self.assertRaisesRegex(UserError, "A DOI looks like"):
                article.doi = wrong

    def test_apa_names(self):
        self.assertEqual(apa_name("Rina Kusuma Wardani"), "Wardani, R. K.")
        self.assertEqual(apa_name("Budi"), "Budi")

    def test_citation(self):
        second = self.env["res.partner"].create({"name": "Budi"})
        article = self._new_article(
            "Judul naskah.", author_ids=[(0, 0, {"partner_id": self.author.id, "sequence": 1}), (0, 0, {"partner_id": second.id, "sequence": 2})]
        )
        article.doi = "10.5555/abc"
        self.assertEqual(article.citation, "Wardani, R. K., & Budi (2030). Judul naskah. Jurnal Tes, 3(1), 1–8. https://doi.org/10.5555/abc")

    def test_delete(self):
        article = self._new_article()
        article.stage = "copyedit"
        with self.assertRaisesRegex(UserError, "new or withdrawn"):
            article.unlink()
        article.action_withdraw()
        article.unlink()

    def test_company_rule(self):
        company = self.env["res.company"].create({"name": "Penerbit Lain"})
        journal = self.env["jurnal.journal"].create({"name": "Lain", "code": "LAIN", "company_id": company.id})
        article = self.env["jurnal.article"].create({"name": "Rahasia", "journal_id": journal.id})
        self.assertFalse(self.env["jurnal.article"].with_user(self.editor).search([("id", "=", article.id)]))
        with self.assertRaises(AccessError):
            article.with_user(self.editor).name = "Diubah"
