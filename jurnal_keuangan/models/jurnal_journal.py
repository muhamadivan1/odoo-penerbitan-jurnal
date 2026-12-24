from odoo import fields, models


class JurnalJournal(models.Model):
    _inherit = "jurnal.journal"

    currency_id = fields.Many2one(related="company_id.currency_id")
    apc_amount = fields.Monetary(string="Publication Fee (APC)", help="Charged to the author after acceptance. Leave zero for a journal without fees.")
    apc_required = fields.Boolean(string="Pay Before Publishing", default=True, help="An issue cannot be published while a fee is still unpaid.")
    apc_product_id = fields.Many2one(
        "product.product", string="Fee Product", domain=[("type", "=", "service")], help="Sets the income account and taxes on the invoice."
    )
    fee_rate_ids = fields.One2many("jurnal.fee.rate", "journal_id", string="Fee Rates")

    _apc_positive = models.Constraint("check (apc_amount >= 0)", "The publication fee cannot be negative.")
