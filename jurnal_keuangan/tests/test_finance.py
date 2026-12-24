from odoo.exceptions import AccessError, UserError
from odoo.fields import Command
from odoo.tests import tagged

from odoo.addons.account.tests.common import AccountTestInvoicingCommon
from odoo.addons.jurnal_produksi.tests.common import ProductionCommon, make_pdf


@tagged("post_install", "-at_install")
class TestFinance(ProductionCommon, AccountTestInvoicingCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.finance = cls._new_user("t_finance", "jurnal_base.group_jurnal_user,account.group_account_invoice")
        cls.journal.write(
            {
                "apc_amount": 500,
                "fee_rate_ids": [
                    Command.create({"kind": "copyedit", "unit": "article", "amount": 30}),
                    Command.create({"kind": "layout", "unit": "page", "amount": 5}),
                    Command.create({"kind": "review", "unit": "article", "amount": 40}),
                ],
            }
        )

    def _invoice(self, article):
        article.with_user(self.finance).action_create_apc_invoice()
        article.apc_move_id.action_post()
        return article.apc_move_id

    def _pay(self, move):
        self.env["account.payment.register"].with_context(active_model="account.move", active_ids=move.ids).create({}).action_create_payments()

    # ------------------------------------------------------------ biaya publikasi
    def test_fee_is_fixed_on_acceptance(self):
        article = self._new_article()
        self.journal.apc_amount = 900
        self.assertEqual((article.apc_total, article.apc_state), (500, "open"))
        self.assertEqual(self._new_article().apc_total, 900)

    def test_invoice_and_payment(self):
        article = self._new_article()
        move = self._invoice(article)
        self.assertRecordValues(move, [{"partner_id": self.author.id, "amount_total": 500, "invoice_origin": article.code}])
        self.assertEqual(article.apc_state, "invoiced")
        with self.assertRaisesRegex(UserError, "no fee to invoice"):
            article.with_user(self.finance).action_create_apc_invoice()
        self._pay(move)
        self.assertEqual(article.apc_state, "paid")

    def test_cancelled_invoice_can_be_made_again(self):
        article = self._new_article()
        move = self._invoice(article)
        move.button_draft()
        move.button_cancel()
        self.assertEqual(article.apc_state, "open")
        self.assertNotEqual(self._invoice(article), move)

    def test_discount(self):
        article = self._new_article()
        with self.assertRaisesRegex(UserError, "why this article gets a discount"):
            article.with_user(self.editor).apc_discount = 50
        article.with_user(self.editor).write({"apc_discount": 50, "apc_discount_reason": "Mahasiswa"})
        self.assertEqual(self._invoice(article).amount_total, 250)
        with self.assertRaisesRegex(UserError, "already invoiced"):
            article.with_user(self.editor).apc_amount = 1
        free = self._new_article()
        free.with_user(self.editor).write({"apc_discount": 100, "apc_discount_reason": "Undangan"})
        self.assertEqual(free.apc_state, "free")

    def test_who_may_do_what(self):
        article = self._new_article()
        with self.assertRaisesRegex(UserError, "Only the managing editor"):
            article.with_user(self.staff).apc_amount = 0
        with self.assertRaises(AccessError):
            article.with_user(self.staff).action_create_apc_invoice()

    def test_issue_waits_for_payment(self):
        galley = self._to_proof()
        galley._answer(self.author, True)
        self.issue.action_start()
        with self.assertRaisesRegex(UserError, "not paid yet"):
            self.issue.action_publish()
        self._pay(self._invoice(galley.article_id.with_env(self.env)))
        self.issue.action_publish()
        self.assertEqual(self.issue.state, "published")

    def test_payment_not_required(self):
        self.journal.apc_required = False
        self._to_proof()._answer(self.author, True)
        self.issue.action_publish()
        self.assertEqual(self.issue.state, "published")

    # ------------------------------------------------------------ honor
    def test_fee_when_a_job_is_done(self):
        article = self._to_layout(pages=8)
        self._to_proof(article)  # PDF-nya 4 halaman, jadi honor layout memakai 4 dan bukan perkiraan 8
        fees = self.env["jurnal.fee"].search([("article_id", "=", article.id)], order="id")
        self.assertRecordValues(
            fees,
            [
                {"kind": "copyedit", "quantity": 1, "amount": 30, "partner_id": self.staff.partner_id.id},
                {"kind": "layout", "quantity": 4, "amount": 20, "partner_id": self.staff.partner_id.id},
            ],
        )

    def test_corrections_are_not_paid_twice(self):
        article = self._to_layout()
        self._to_proof(article)._answer(self.author, False, "Perbaiki")
        galley = self._upload(article, content=make_pdf(5))
        galley.action_check_all()
        galley.action_send()
        self.assertEqual(self.env["jurnal.fee"].search_count([("article_id", "=", article.id), ("kind", "=", "layout")]), 1)

    def test_bills(self):
        first, second = self._to_layout(), self._to_layout()
        reviewer = self.env["res.partner"].create({"name": "Mitra Bestari"})
        self.env["jurnal.fee"].create({"partner_id": reviewer.id, "article_id": first.id})
        fees = self.env["jurnal.fee"].search([("article_id", "in", (first + second).ids)])
        fees.with_user(self.finance).action_create_bills()
        bills = fees.move_id.sorted("amount_total")
        self.assertRecordValues(bills, [{"partner_id": reviewer.id, "amount_total": 40}, {"partner_id": self.staff.partner_id.id, "amount_total": 60}])
        self.assertEqual(set(fees.mapped("state")), {"billed"})
        with self.assertRaisesRegex(UserError, "not billed yet"):
            fees.action_create_bills()
        with self.assertRaisesRegex(UserError, "already on a bill"):
            fees[0].quantity = 9

    def test_staff_only_see_their_own_fee(self):
        self._to_layout()
        Fee = self.env["jurnal.fee"]
        self.assertTrue(Fee.with_user(self.staff).search_count([]))
        self.assertFalse(Fee.with_user(self.other).search_count([]))
        self.assertTrue(Fee.with_user(self.finance).search_count([]))
        with self.assertRaises(AccessError):
            Fee.with_user(self.staff).search([], limit=1).rate = 9999
