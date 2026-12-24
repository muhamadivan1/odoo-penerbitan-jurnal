from odoo import fields, models


class JurnalJournal(models.Model):
    _inherit = "jurnal.journal"

    trim_width = fields.Integer(string="Page Width (mm)", default=210, required=True)
    trim_height = fields.Integer(string="Page Height (mm)", default=297, required=True)
    proof_days = fields.Integer(string="Days for the Author", default=3, required=True, help="Working days the author gets to answer a proof.")

    _trim_positive = models.Constraint("check (trim_width > 0 and trim_height > 0 and proof_days > 0)", "Page size and days must be greater than zero.")
