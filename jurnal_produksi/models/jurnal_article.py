from odoo import api, fields, models
from odoo.exceptions import UserError

WORK_STAGES = ("copyedit", "layout", "proof")
ORDER = ["accepted", "copyedit", "layout", "proof", "ready", "published"]


class JurnalArticle(models.Model):
    _inherit = "jurnal.article"

    job_ids = fields.One2many("jurnal.job", "article_id", string="Jobs")
    open_job_id = fields.Many2one("jurnal.job", string="Current Job", compute="_compute_open_job", store=True)
    assigned_id = fields.Many2one(related="open_job_id.user_id", string="Assigned To", store=True)
    date_deadline = fields.Date(related="open_job_id.date_deadline", string="Deadline", store=True)
    is_late = fields.Boolean(related="open_job_id.is_late")
    galley_ids = fields.One2many("jurnal.galley", "article_id", string="Proofs")
    current_galley_id = fields.Many2one("jurnal.galley", string="Latest Proof", compute="_compute_current_galley", store=True)
    galley_state = fields.Selection(related="current_galley_id.state", string="Proof Status")
    galley_count = fields.Integer(compute="_compute_current_galley", store=True)
    open_mark_count = fields.Integer(related="current_galley_id.open_mark_count", string="Open Corrections")

    @api.depends("job_ids.state")
    def _compute_open_job(self):
        for article in self:
            article.open_job_id = article.job_ids.filtered(lambda j: j.state in ("todo", "doing")).sorted("id")[-1:]

    @api.depends("galley_ids.version")
    def _compute_current_galley(self):
        for article in self:
            article.current_galley_id = article.galley_ids.sorted("version")[-1:]
            article.galley_count = len(article.galley_ids)

    def _check_job_owner(self):
        """Pekerjaan orang lain tidak bisa diselesaikan diam-diam, kecuali oleh redaktur."""
        self.ensure_one()
        job = self.sudo().open_job_id
        if job.user_id and job.user_id != self.env.user and not self._is_manager():
            raise UserError(self.env._("%(article)s is assigned to %(user)s.", article=self.code, user=job.user_id.name))

    def _check_stage_change(self, new):
        result = super()._check_stage_change(new)
        if self.stage in WORK_STAGES:
            self._check_job_owner()
        galley = self.sudo().current_galley_id
        if (self.stage, new) == ("layout", "proof"):
            if galley.state != "draft":
                raise UserError(self.env._("Upload a new proof of %s before sending it to the author.", self.code))
            galley.with_user(self.env.user)._check_sendable()
        if (self.stage, new) == ("proof", "ready") and galley.state != "approved":
            raise UserError(self.env._("The author has not approved the proof of %s yet.", self.code))
        return result

    def _on_stage_changed(self, old):
        result = super()._on_stage_changed(old)
        article = self.sudo()
        forward = self.stage in ORDER and old in ORDER and ORDER.index(self.stage) > ORDER.index(old)
        # Perbaikan bukti cetak juga berarti tugas proofreading putaran ini selesai
        finished = forward or (old == "proof" and self.stage == "layout")
        article.job_ids.filtered(lambda j: j.state in ("todo", "doing"))._finish("done" if finished else "cancelled")
        if self.stage in WORK_STAGES:
            job = self.env["jurnal.job"]._open_for(article, self.stage)
            if job.user_id and job.user_id != self.env.user:
                article.message_subscribe(partner_ids=job.user_id.partner_id.ids)
        galley = article.current_galley_id
        if self.stage == "proof" and galley.state == "draft":
            galley.with_user(self.env.user)._send_to_author()
        elif self.stage == "layout" and galley.state in ("sent", "approved"):
            galley.state = "corrections"
        return result

    def action_next_stage(self):
        """Tombol utama di formulir: selesaikan tahap ini dan lanjut."""
        for article in self:
            if article.stage not in ORDER[:4]:
                raise UserError(self.env._("%s has no next step here.", article.code))
            article.write({"stage": ORDER[ORDER.index(article.stage) + 1]})

    def action_upload_galley(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("New Proof"),
            "res_model": "jurnal.galley",
            "views": [[self.env.ref("jurnal_produksi.jurnal_galley_view_form_upload").id, "form"]],
            "target": "new",
            "context": {"default_article_id": self.id},
        }

    def action_check_galley(self):
        """Langsung ke versi terbaru, karena hanya versi itu yang bisa diperiksa dan dikirim."""
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": "jurnal.galley", "res_id": self.current_galley_id.id, "views": [[False, "form"]]}

    def action_view_galleys(self):
        self.ensure_one()
        action = {
            "type": "ir.actions.act_window",
            "name": self.env._("Proofs"),
            "res_model": "jurnal.galley",
            "domain": [("article_id", "=", self.id)],
            "context": {"create": False},
        }
        if self.galley_count == 1:
            return {**action, "res_id": self.galley_ids.id, "views": [[False, "form"]]}
        return {**action, "views": [[False, "list"], [False, "form"]]}
