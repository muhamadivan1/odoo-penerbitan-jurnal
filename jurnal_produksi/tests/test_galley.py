import base64
from datetime import date

from freezegun import freeze_time

from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import ProductionCommon, make_pdf
from .test_preflight import LOG


@tagged("post_install", "-at_install")
class TestGalley(ProductionCommon):
    def test_upload_updates_the_page_numbers(self):
        article, after = self._to_layout(pages=8, position=1), self._new_article(pages=5, position=2)
        self.assertEqual(after.first_page, 9)
        galley = self._upload(article, content=make_pdf(11))
        self.assertEqual((galley.version, galley.page_count, article.page_count), (1, 11, 11))
        self.assertEqual(after.first_page, 12)

    def test_upload_only_in_layout_and_by_the_owner(self):
        with self.assertRaisesRegex(UserError, "while the article is in layout"):
            self._upload(self._new_article(), user=self.staff)
        with self.assertRaisesRegex(UserError, "assigned to"):
            self._upload(self._to_layout(), user=self.other)

    def test_same_file_twice(self):
        article, content = self._to_layout(), make_pdf()
        first = self._upload(article, content=content)
        with self.assertRaisesRegex(UserError, "same file as version 1"):
            self._upload(article, content=content)
        second = self._upload(article, content=make_pdf(5))
        self.assertEqual((first.state, second.version), ("replaced", 2))
        self.assertEqual(article.current_galley_id, second)
        self.assertEqual(article.action_check_galley()["res_id"], second.id)

    def test_broken_file(self):
        with self.assertRaisesRegex(UserError, "cannot be read as a PDF"):
            self._upload(self._to_layout(), content=b"bukan pdf")

    def test_automatic_checks(self):
        self.journal.trim_width, self.journal.trim_height = 176, 250
        galley = self._upload(self._to_layout(), content=make_pdf(2, title=None, text="Halo"), latex_log=base64.b64encode(LOG))
        results = dict(galley.check_ids.filtered(lambda c: not c.is_manual).mapped(lambda c: (c.name, c.result)))
        self.assertEqual(
            results,
            {
                "Page size": "fail",
                "Fonts embedded": "fail",
                "Title in PDF properties": "warning",
                "LaTeX errors": "fail",
                "Citations and references": "fail",
                "Lines inside the margin": "warning",
            },
        )
        self.assertEqual(galley.check_state, "fail")
        with self.assertRaisesRegex(UserError, "Fonts embedded"):
            galley.action_send()

    def test_check_again(self):
        """Ukuran halaman di pengaturan jurnal salah, diperbaiki, lalu bukti cetaknya diperiksa ulang."""
        self.journal.trim_width = 176
        galley = self._upload(self._to_layout())
        self.assertEqual(galley.check_state, "fail")
        self.journal.trim_width = 210
        galley.action_run_checks()
        self.assertEqual(galley.check_state, "todo")
        galley.action_check_all()
        galley.action_send()
        with self.assertRaisesRegex(UserError, "Only a draft"):
            galley.action_run_checks()

    def test_automatic_result_cannot_be_ticked(self):
        galley = self._upload(self._to_layout(), content=make_pdf(2, text="Halo"))
        galley.check_ids.with_user(self.staff).action_pass()
        self.assertEqual(galley.check_state, "fail")

    def test_manual_checks_come_from_the_journal(self):
        other = self.env["jurnal.journal"].create({"name": "Lain", "code": "LAIN"})
        self.env["jurnal.check.template"].create([{"name": "Khusus kami", "journal_ids": self.journal.ids}, {"name": "Jurnal lain", "journal_ids": other.ids}])
        names = self._upload(self._to_layout()).check_ids.mapped("name")
        self.assertIn("Khusus kami", names)
        self.assertNotIn("Jurnal lain", names)

    @freeze_time("2030-05-09 03:00:00")  # Kamis
    def test_send(self):
        article = self._to_layout()
        galley = self._upload(article)
        with self.assertRaisesRegex(UserError, "Finish these checks"):
            article.with_user(self.staff).stage = "proof"  # menyeret kartu melewati aturan yang sama
        galley.action_check_all()
        article.with_user(self.staff).stage = "proof"
        # Tiga hari kerja sesudah Kamis: Jumat, Senin, Selasa
        self.assertRecordValues(galley, [{"state": "sent", "sent_on": date(2030, 5, 9), "answer_due": date(2030, 5, 14)}])
        self.assertEqual(article.assigned_id, self.proofreader)
        mail = self.env["mail.mail"].sudo().search([("model", "=", "jurnal.galley"), ("res_id", "=", galley.id)])
        self.assertIn(self.author, mail.recipient_ids)
        self.assertIn(galley.access_token, mail.body_html)

    def test_author_without_email(self):
        self.author.email = False
        galley = self._upload(self._to_layout())
        galley.action_check_all()
        with self.assertRaisesRegex(UserError, "no email"):
            galley.action_send()

    def test_corrections_go_back_to_the_same_person(self):
        article = self._to_layout()
        galley = self._to_proof(article)
        self.env["jurnal.mark"].create({"galley_id": galley.id, "page": 1, "x": 0.5, "y": 0.5, "body": "Salah ketik"})
        with self.assertRaisesRegex(UserError, "Remove your corrections"):
            galley._answer(self.author, True)
        galley._answer(self.author, False)
        self.assertEqual((galley.state, article.stage, article.open_job_id.round, article.assigned_id), ("corrections", "layout", 2, self.staff))
        with self.assertRaisesRegex(UserError, "Upload a new proof"):
            article.stage = "proof"
        with self.assertRaisesRegex(UserError, "already been answered"):
            galley._answer(self.author, True)

    def test_answer_needs_content(self):
        with self.assertRaisesRegex(UserError, "Mark at least one correction"):
            self._to_proof()._answer(self.author, False)

    def test_approval(self):
        galley = self._to_proof()
        with self.assertRaisesRegex(UserError, "not approved the proof"):
            galley.article_id.with_user(self.proofreader).stage = "ready"
        galley._answer(self.author, True)
        self.assertEqual((galley.state, galley.article_id.stage, galley.answered_by_id), ("approved", "ready", self.author))
        self.assertTrue(galley.article_id.doi)

    def test_approve_for_the_author(self):
        galley = self._to_proof()
        with self.assertRaisesRegex(UserError, "Only the managing editor"):
            galley.with_user(self.staff).action_approve_for_author()
        galley.with_user(self.editor).action_approve_for_author()
        self.assertEqual(galley.answered_by_id, self.editor.partner_id)

    def test_status_and_file_are_protected(self):
        galley = self._upload(self._to_layout()).with_user(self.staff)
        for vals in ({"state": "approved"}, {"page_count": 1}, {"pdf": base64.b64encode(make_pdf(9))}):
            with self.subTest(vals=list(vals)), self.assertRaises(UserError):
                galley.write(vals)

    def test_marks(self):
        galley = self._to_proof()
        mark = self.env["jurnal.mark"].create({"galley_id": galley.id, "page": 4, "x": 0, "y": 1, "body": "Asli"})
        with self.assertRaisesRegex(UserError, "outside the page"):
            mark.page = 5
        with self.assertRaisesRegex(UserError, "words of the author"):
            mark.with_user(self.staff).body = "Diubah"
        with self.assertRaisesRegex(UserError, "why a correction is declined"):
            mark.with_user(self.staff).state = "declined"
        mark.with_user(self.staff).action_fixed()
        self.assertEqual(galley.open_mark_count, 0)

    def test_reminder_is_sent_once(self):
        galley = self._to_proof()
        mails = self.env["mail.mail"].sudo()
        before = mails.search_count([("res_id", "=", galley.id), ("model", "=", "jurnal.galley")])
        for day, extra in ((galley.sent_on, 0), (galley.answer_due, 1)):
            with freeze_time(f"{day} 03:00:00"):
                self.env["jurnal.galley"]._cron_remind_authors()
            self.assertEqual(mails.search_count([("res_id", "=", galley.id), ("model", "=", "jurnal.galley")]) - before, extra)

    def test_publish(self):
        galley = self._to_proof()
        galley._answer(self.author, True)
        article = galley.article_id
        self.issue.action_start()
        with self.assertRaisesRegex(UserError, "Only the managing editor|not allowed"):
            self.issue.with_user(self.staff).action_publish()
        self.issue.with_user(self.editor).action_publish()
        self.assertEqual((self.issue.state, article.stage), ("published", "published"))
        for record, vals in (
            (article, {"name": "Lain"}),
            (article, {"page_count": 3}),
            (article, {"stage": "layout"}),
            (self.issue, {"start_page": 7}),
            (self.issue, {"state": "production"}),
        ):
            with self.subTest(vals=vals), self.assertRaises(UserError):
                record.write(vals)
        with self.assertRaisesRegex(UserError, "already published"):
            self._new_article()
