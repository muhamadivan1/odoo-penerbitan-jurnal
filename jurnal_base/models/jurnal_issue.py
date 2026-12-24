from odoo import api, fields, models
from odoo.exceptions import UserError


class JurnalIssue(models.Model):
    _name = "jurnal.issue"
    _description = "Journal Issue"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "planned_date desc, id desc"

    name = fields.Char(compute="_compute_name", store=True)
    journal_id = fields.Many2one("jurnal.journal", required=True, ondelete="restrict", index=True)
    company_id = fields.Many2one(related="journal_id.company_id", store=True)
    code = fields.Char(related="journal_id.code")
    color = fields.Integer(related="journal_id.color")
    volume = fields.Integer(required=True, default=1)
    number = fields.Integer(required=True, default=1)
    year = fields.Integer(compute="_compute_year", store=True)
    theme = fields.Char(help="Only for a special issue.")
    planned_date = fields.Date(string="Publication Date", required=True, tracking=True, default=fields.Date.context_today)
    published_on = fields.Date(readonly=True, copy=False)
    state = fields.Selection(
        [("planned", "Planned"), ("production", "In Production"), ("published", "Published")],
        default="planned",
        required=True,
        tracking=True,
        copy=False,
        index=True,
    )
    start_page = fields.Integer(required=True, default=1, help="Continue from the previous issue if page numbers run through the volume.")
    article_ids = fields.One2many("jurnal.article", "issue_id", string="Articles")
    article_count = fields.Integer(compute="_compute_totals", store=True)
    ready_count = fields.Integer(compute="_compute_totals", store=True)
    progress = fields.Integer(compute="_compute_totals", store=True, aggregator="avg")
    page_total = fields.Integer(string="Pages", compute="_compute_totals", store=True)

    _volume_number_unique = models.Constraint("unique (journal_id, volume, number)", "This journal already has an issue with that volume and number.")
    _numbers_positive = models.Constraint("check (volume > 0 and number > 0 and start_page > 0)", "Volume, number and first page must be at least 1.")

    @api.depends("journal_id.code", "volume", "number", "year")
    def _compute_name(self):
        for issue in self:
            issue.name = f"{issue.journal_id.code or ''} Vol. {issue.volume} No. {issue.number} ({issue.year})"

    @api.depends("planned_date")
    def _compute_year(self):
        for issue in self:
            issue.year = issue.planned_date.year if issue.planned_date else 0

    # Bobot kemajuan tiap tahap, dipakai agar angka edisi naik sejak penyuntingan, bukan hanya saat naskah siap
    _STAGE_WEIGHT = {"accepted": 0, "copyedit": 20, "layout": 45, "proof": 75, "ready": 100, "published": 100}

    @api.depends("article_ids.stage", "article_ids.last_page", "start_page")
    def _compute_totals(self):
        for issue in self:
            articles = issue.article_ids.filtered(lambda a: a.stage != "withdrawn")
            issue.article_count = len(articles)
            issue.ready_count = len(articles.filtered(lambda a: a.stage in ("ready", "published")))
            issue.progress = sum(self._STAGE_WEIGHT[a.stage] for a in articles) // len(articles) if articles else 0
            issue.page_total = max([*articles.mapped("last_page"), issue.start_page - 1]) - issue.start_page + 1

    # ------------------------------------------------------------ aturan
    def write(self, vals):
        """Aturan status ada di write(), jadi tombol, seret kartu, impor, dan RPC melewati pemeriksaan yang sama."""
        if "state" in vals:
            changing = self.filtered(lambda i: i.state != vals["state"])
            if changing.filtered(lambda i: i.state == "published"):
                raise UserError(self.env._("A published issue cannot be opened again. Readers may already cite it."))
            if changing and vals["state"] == "published":
                changing._check_publish()
                vals = {**vals, "published_on": fields.Date.context_today(self)}
        frozen = {"journal_id", "volume", "number", "start_page", "planned_date"} & vals.keys()
        if frozen and self.filtered(lambda i: i.state == "published"):
            raise UserError(self.env._("The numbering of a published issue is final."))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_if_empty(self):
        if self.article_ids:
            raise UserError(self.env._("Move the articles to another issue before deleting this one."))

    def _check_publish(self):
        """Diperluas modul lain, misalnya pemeriksaan APC di jurnal_keuangan."""
        if not self.env.su and not self.env.user.has_group("jurnal_base.group_jurnal_manager"):
            raise UserError(self.env._("Only the managing editor can publish an issue."))
        for issue in self:
            articles = issue.article_ids.filtered(lambda a: a.stage != "withdrawn")
            if not articles:
                raise UserError(self.env._("%s has no articles yet.", issue.name))
            waiting = articles.filtered(lambda a: a.stage != "ready")
            if waiting:
                raise UserError(self.env._("These articles are not ready yet:\n%s", "\n".join(waiting.mapped("display_name"))))

    # ------------------------------------------------------------ susunan halaman
    def _ordered_articles(self):
        self.ensure_one()
        return self.article_ids.filtered(lambda a: a.stage != "withdrawn").sorted(lambda a: (a.position, a._origin.id or 0))

    def reorder_articles(self, article_ids):
        """Dipanggil layar susunan halaman setelah naskah diseret. Daftar yang tidak cocok ditolak seluruhnya."""
        self.ensure_one()
        articles = self._ordered_articles()
        if sorted(article_ids) != sorted(articles.ids):
            raise UserError(self.env._("Somebody else changed this issue. Reload the page and try again."))
        for index, article_id in enumerate(article_ids, 1):
            self.env["jurnal.article"].browse(article_id).position = index * 10

    # ------------------------------------------------------------ tombol
    def action_start(self):
        self.write({"state": "production"})

    def action_publish(self):
        self.write({"state": "published"})
        self.article_ids.filtered(lambda a: a.stage == "ready").write({"stage": "published"})
        for issue in self:
            issue.message_post(body=self.env._("Published with %(articles)s articles, %(pages)s pages.", articles=issue.article_count, pages=issue.page_total))

    def action_view_articles(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id("jurnal_base.action_jurnal_article")
        return {**action, "domain": [("issue_id", "=", self.id)], "context": {"default_issue_id": self.id, "default_journal_id": self.journal_id.id}}

    @api.onchange("journal_id")
    def _onchange_journal_id(self):
        """Usulkan nomor berikutnya dan sambung nomor halaman selama volumenya sama."""
        last = self.search([("journal_id", "=", self.journal_id.id)], order="volume desc, number desc", limit=1) if self.journal_id else self.browse()
        if last:
            self.volume, self.number = last.volume, last.number + 1
            self.start_page = last.start_page + last.page_total
