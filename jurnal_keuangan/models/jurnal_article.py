from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError


class JurnalArticle(models.Model):
    _inherit = "jurnal.article"

    currency_id = fields.Many2one(related="company_id.currency_id")
    apc_amount = fields.Monetary(string="Publication Fee", compute="_compute_apc_amount", store=True, readonly=False, precompute=True, tracking=True)
    apc_discount = fields.Float(string="Discount (%)", aggregator=None, tracking=True, copy=False)
    apc_discount_reason = fields.Char(string="Discount Reason", copy=False)
    apc_total = fields.Monetary(string="Fee to Pay", compute="_compute_apc_total", store=True)
    apc_move_id = fields.Many2one("account.move", string="Fee Invoice", readonly=True, copy=False)
    apc_state = fields.Selection(
        [("free", "No Fee"), ("open", "To Invoice"), ("invoiced", "Invoiced"), ("paid", "Paid")], string="Fee Status", compute="_compute_apc_state", store=True
    )
    fee_ids = fields.One2many("jurnal.fee", "article_id", string="Team Fees")

    _discount_range = models.Constraint("check (apc_discount >= 0 and apc_discount <= 100)", "A discount is between 0 and 100 percent.")

    @api.depends("journal_id")
    def _compute_apc_amount(self):
        """Tarif disalin saat naskah masuk. Kenaikan tarif jurnal tidak mengubah naskah yang sudah diterima."""
        for article in self:
            article.apc_amount = article.journal_id.apc_amount

    @api.depends("apc_amount", "apc_discount")
    def _compute_apc_total(self):
        for article in self:
            total = article.apc_amount * (1 - article.apc_discount / 100)
            article.apc_total = article.currency_id.round(total) if article.currency_id else total

    @api.depends("apc_total", "apc_move_id.state", "apc_move_id.payment_state")
    def _compute_apc_state(self):
        for article in self:
            move = article.apc_move_id
            if move and move.state != "cancel":
                article.apc_state = "paid" if move.payment_state in ("paid", "in_payment") else "invoiced"
            else:
                article.apc_state = "open" if article.apc_total else "free"

    def write(self, vals):
        if {"apc_amount", "apc_discount", "apc_discount_reason", "apc_move_id"} & vals.keys() and not self.env.su:
            if not self._is_manager():
                raise UserError(self.env._("Only the managing editor can change the publication fee."))
            if "apc_move_id" in vals:
                raise UserError(self.env._("Use the button to create the invoice."))
            if self.filtered(lambda a: a.apc_state in ("invoiced", "paid")):
                raise UserError(self.env._("The fee is already invoiced. Cancel the invoice first."))
            if vals.get("apc_discount") and not all(vals.get("apc_discount_reason", article.apc_discount_reason) for article in self):
                raise UserError(self.env._("Write why this article gets a discount."))
        return super().write(vals)

    def action_create_apc_invoice(self):
        if not self.env.user.has_group("account.group_account_invoice"):
            raise AccessError(self.env._("Only finance can create invoices."))
        moves = self.env["account.move"]
        for article in self:
            if article.apc_state != "open":
                raise UserError(self.env._("%s has no fee to invoice.", article.code))
            if not article.corresponding_id:
                raise UserError(self.env._("Add an author to %s first.", article.code))
            journal = article.journal_id
            line = {
                "name": self.env._("Publication fee %(journal)s, %(article)s", journal=journal.name, article=article.display_name),
                "quantity": 1,
                "price_unit": article.apc_amount,
                "discount": article.apc_discount,
            }
            if journal.apc_product_id:
                line["product_id"] = journal.apc_product_id.id
            else:
                line["tax_ids"] = [fields.Command.clear()]
            move = moves.with_company(article.company_id).create(
                {
                    "move_type": "out_invoice",
                    "partner_id": article.corresponding_id.id,
                    "invoice_date": fields.Date.context_today(self),
                    "invoice_origin": article.code,
                    "invoice_line_ids": [fields.Command.create(line)],
                }
            )
            article.sudo().apc_move_id = move
            moves += move
        return moves[:1]._jurnal_open() if len(moves) == 1 else {"type": "ir.actions.client", "tag": "soft_reload"}

    def action_view_apc_invoice(self):
        return self.apc_move_id._jurnal_open()


class AccountMove(models.Model):
    _inherit = "account.move"

    def _jurnal_open(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": "account.move", "res_id": self.id, "views": [[False, "form"]]}
