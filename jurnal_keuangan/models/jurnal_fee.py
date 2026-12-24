from collections import defaultdict

from odoo import api, fields, models
from odoo.exceptions import UserError

KINDS = [("review", "Peer Review"), ("copyedit", "Copyediting"), ("layout", "Layout"), ("proof", "Proofreading")]


class JurnalFeeRate(models.Model):
    _name = "jurnal.fee.rate"
    _description = "Fee Rate"
    _order = "journal_id, kind"

    journal_id = fields.Many2one("jurnal.journal", required=True, ondelete="cascade", index=True)
    currency_id = fields.Many2one(related="journal_id.company_id.currency_id")
    kind = fields.Selection(KINDS, required=True)
    unit = fields.Selection([("page", "Per Page"), ("article", "Per Article")], default="page", required=True)
    amount = fields.Monetary(required=True)

    _kind_unique = models.Constraint("unique (journal_id, kind)", "There is already a rate for this kind of work.")
    _amount_positive = models.Constraint("check (amount >= 0)", "A rate cannot be negative.")


class JurnalFee(models.Model):
    _name = "jurnal.fee"
    _description = "Fee for Journal Work"
    _order = "date desc, id desc"
    _rec_name = "article_id"

    partner_id = fields.Many2one("res.partner", string="Payee", required=True, index=True)
    article_id = fields.Many2one("jurnal.article", required=True, ondelete="restrict", index=True)
    journal_id = fields.Many2one(related="article_id.journal_id", store=True)
    company_id = fields.Many2one(related="article_id.company_id", store=True)
    currency_id = fields.Many2one(related="company_id.currency_id")
    job_id = fields.Many2one("jurnal.job", readonly=True, ondelete="restrict", copy=False)
    kind = fields.Selection(KINDS, required=True, default="review")
    date = fields.Date(required=True, default=fields.Date.context_today)
    quantity = fields.Float(default=1, required=True)
    rate = fields.Monetary(compute="_compute_rate", store=True, readonly=False, precompute=True, aggregator=None)
    amount = fields.Monetary(compute="_compute_amount", store=True)
    move_id = fields.Many2one("account.move", string="Bill", readonly=True, copy=False)
    state = fields.Selection([("open", "To Bill"), ("billed", "Billed"), ("paid", "Paid")], compute="_compute_state", store=True)

    _job_unique = models.Constraint("unique (job_id)", "This job already has a fee.")
    _quantity_positive = models.Constraint("check (quantity > 0)", "The quantity must be greater than zero.")

    @api.depends("article_id.journal_id", "kind")
    def _compute_rate(self):
        for fee in self:
            fee.rate = fee.article_id.journal_id.fee_rate_ids.filtered(lambda r, fee=fee: r.kind == fee.kind)[:1].amount

    @api.depends("quantity", "rate")
    def _compute_amount(self):
        for fee in self:
            fee.amount = fee.quantity * fee.rate

    @api.depends("move_id.state", "move_id.payment_state")
    def _compute_state(self):
        for fee in self:
            if not fee.move_id or fee.move_id.state == "cancel":
                fee.state = "open"
            else:
                fee.state = "paid" if fee.move_id.payment_state in ("paid", "in_payment") else "billed"

    def write(self, vals):
        if {"partner_id", "quantity", "rate", "article_id", "kind", "move_id"} & vals.keys() and self.filtered(lambda f: f.state != "open"):
            raise UserError(self.env._("This fee is already on a bill."))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_if_open(self):
        if self.filtered(lambda f: f.state != "open"):
            raise UserError(self.env._("This fee is already on a bill."))

    def action_create_bills(self):
        """Satu tagihan per orang untuk semua honor yang dipilih, dengan rincian per naskah."""
        groups = defaultdict(self.browse)
        for fee in self.filtered(lambda f: f.state == "open"):
            groups[fee.partner_id, fee.company_id] += fee
        if not groups:
            raise UserError(self.env._("Choose fees that are not billed yet."))
        labels = dict(self._fields["kind"]._description_selection(self.env))
        moves = self.env["account.move"]
        for (partner, company), fees in groups.items():
            move = moves.with_company(company).create(
                {
                    "move_type": "in_invoice",
                    "partner_id": partner.id,
                    "invoice_date": fields.Date.context_today(self),
                    "invoice_line_ids": [
                        fields.Command.create(
                            {
                                "name": f"{labels[fee.kind]} {fee.article_id.code}",
                                "quantity": fee.quantity,
                                "price_unit": fee.rate,
                                "tax_ids": [fields.Command.clear()],
                            }
                        )
                        for fee in fees
                    ],
                }
            )
            fees.move_id = move
            moves += move
        action = self.env["ir.actions.act_window"]._for_xml_id("account.action_move_in_invoice_type")
        return {**action, "domain": [("id", "in", moves.ids)], "context": {"create": False}}
