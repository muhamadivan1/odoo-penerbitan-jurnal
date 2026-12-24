from odoo import models


class JurnalJob(models.Model):
    _inherit = "jurnal.job"

    def _finish(self, state="done"):
        """Honor muncul saat pekerjaan selesai. Putaran perbaikan sudah termasuk, jadi hanya putaran pertama yang dihitung."""
        result = super()._finish(state)
        for job in self.sudo().filtered(lambda j: j.state == "done" and j.round == 1 and j.user_id):
            rate = job.journal_id.fee_rate_ids.filtered(lambda r, job=job: r.kind == job.kind)
            if rate.amount:
                self.env["jurnal.fee"].sudo().create(
                    {
                        "partner_id": job.user_id.partner_id.id,
                        "article_id": job.article_id.id,
                        "job_id": job.id,
                        "kind": job.kind,
                        "quantity": job.pages if rate.unit == "page" else 1,
                    }
                )
        return result
