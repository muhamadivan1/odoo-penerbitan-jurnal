from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class JurnalMark(models.Model):
    _name = "jurnal.mark"
    _description = "Correction on a Proof"
    _order = "page, y, x, id"

    galley_id = fields.Many2one("jurnal.galley", required=True, ondelete="cascade", index=True)
    company_id = fields.Many2one(related="galley_id.company_id", store=True)
    # Posisi disimpan sebagai pecahan halaman, jadi tetap tepat pada ukuran layar apa pun
    page = fields.Integer(required=True)
    x = fields.Float(required=True, digits=(6, 5))
    y = fields.Float(required=True, digits=(6, 5))
    body = fields.Text(string="Correction", required=True)
    partner_id = fields.Many2one("res.partner", string="Written By", readonly=True)
    state = fields.Selection([("open", "Open"), ("fixed", "Fixed"), ("declined", "Declined")], default="open", required=True)
    answer = fields.Char(help="Shown to the author.")

    @api.constrains("page", "x", "y")
    def _check_position(self):
        for mark in self:
            if not (1 <= mark.page <= mark.galley_id.page_count and 0 <= mark.x <= 1 and 0 <= mark.y <= 1):
                raise ValidationError(self.env._("The correction is outside the page."))

    @api.constrains("state", "answer")
    def _check_answer(self):
        if self.filtered(lambda m: m.state == "declined" and not m.answer):
            raise ValidationError(self.env._("Tell the author why a correction is declined."))

    def write(self, vals):
        if not self.env.su and set(vals) - {"state", "answer"}:
            raise UserError(self.env._("The words of the author cannot be changed."))
        return super().write(vals)

    def action_fixed(self):
        self.write({"state": "fixed"})
