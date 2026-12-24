from odoo import models
from odoo.exceptions import UserError


class JurnalIssue(models.Model):
    _inherit = "jurnal.issue"

    def _check_publish(self):
        result = super()._check_publish()
        for issue in self.filtered("journal_id.apc_required"):
            unpaid = issue.sudo().article_ids.filtered(lambda a: a.stage != "withdrawn" and a.apc_state in ("open", "invoiced"))
            if unpaid:
                raise UserError(self.env._("The publication fee of these articles is not paid yet:\n%s", "\n".join(unpaid.mapped("display_name"))))
        return result
