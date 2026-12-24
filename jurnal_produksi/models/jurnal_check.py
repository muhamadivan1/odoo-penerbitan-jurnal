from odoo import fields, models


class JurnalCheckTemplate(models.Model):
    _name = "jurnal.check.template"
    _description = "Layout Checklist Item"
    _order = "sequence, id"

    name = fields.Char(required=True, translate=True)
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    journal_ids = fields.Many2many("jurnal.journal", string="Journals", help="Leave empty to use it for every journal.")


class JurnalCheck(models.Model):
    _name = "jurnal.check"
    _description = "Proof Check"
    _order = "is_manual, sequence, id"

    galley_id = fields.Many2one("jurnal.galley", required=True, ondelete="cascade", index=True)
    sequence = fields.Integer(default=10)
    name = fields.Char(required=True)
    is_manual = fields.Boolean()
    result = fields.Selection([("todo", "To Check"), ("pass", "Passed"), ("warning", "Warning"), ("fail", "Failed")], default="todo", required=True)
    detail = fields.Char()
    user_id = fields.Many2one("res.users", string="Checked By", readonly=True)

    def action_pass(self):
        """Hanya butir manual yang bisa dicentang orang. Hasil pemeriksaan otomatis tidak bisa diubah."""
        checks = self.filtered(lambda c: c.is_manual and c.galley_id.state == "draft")
        checks.sudo().write({"result": "pass", "user_id": self.env.user.id})
