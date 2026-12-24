import re

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

STAGES = [
    ("accepted", "Accepted"),
    ("copyedit", "Copyediting"),
    ("layout", "Layout"),
    ("proof", "Author Proof"),
    ("ready", "Ready"),
    ("published", "Published"),
    ("withdrawn", "Withdrawn"),
]
# Perpindahan yang boleh. Mundur diizinkan karena bukti cetak sering kembali ke layout
MOVES = {
    "accepted": {"copyedit", "withdrawn"},
    "copyedit": {"accepted", "layout", "withdrawn"},
    "layout": {"copyedit", "proof", "withdrawn"},
    "proof": {"layout", "ready", "withdrawn"},
    "ready": {"layout", "published", "withdrawn"},
    "published": set(),
    "withdrawn": {"accepted"},
}


class JurnalArticle(models.Model):
    _name = "jurnal.article"
    _description = "Article"
    _inherit = ["mail.thread.cc", "mail.activity.mixin"]
    _order = "priority desc, position, id"
    _rec_names_search = ["name", "code", "doi"]

    code = fields.Char(string="Number", readonly=True, copy=False, index=True)
    name = fields.Char(string="Title", required=True, tracking=True)
    journal_id = fields.Many2one("jurnal.journal", required=True, ondelete="restrict", index=True)
    journal_code = fields.Char(related="journal_id.code")
    company_id = fields.Many2one(related="journal_id.company_id", store=True)
    issue_id = fields.Many2one("jurnal.issue", ondelete="restrict", index=True, tracking=True, copy=False)
    # Sengaja tidak bernama "sequence". Odoo menulis ulang kolom bernama itu setiap kali kartu diseret di papan,
    # jadi memindahkan kartu akan ikut mengacak nomor halaman seluruh edisi
    position = fields.Integer(string="Order in Issue", default=10)
    section = fields.Selection(
        [("editorial", "Editorial"), ("research", "Research Article"), ("review", "Review Article"), ("case", "Case Study")], default="research", required=True
    )
    stage = fields.Selection(STAGES, default="accepted", required=True, tracking=True, copy=False, index=True, group_expand="_group_expand_stage")
    priority = fields.Selection([("0", "Normal"), ("1", "Urgent")], default="0")
    language = fields.Selection([("id", "Indonesian"), ("en", "English")], default="id", required=True)
    author_ids = fields.One2many("jurnal.article.author", "article_id", string="Authors", copy=True)
    author_names = fields.Char(compute="_compute_authors", store=True)
    corresponding_id = fields.Many2one("res.partner", string="Corresponding Author", compute="_compute_authors", store=True)
    abstract = fields.Text()
    keywords = fields.Char(help="Separate with commas.")
    accepted_on = fields.Date(default=fields.Date.context_today)
    published_on = fields.Date(related="issue_id.published_on", store=True)
    doi = fields.Char(string="DOI", copy=False, tracking=True)
    citation = fields.Char(compute="_compute_citation")
    page_count = fields.Integer(string="Pages", default=8, tracking=True, copy=False)
    first_page = fields.Integer(compute="_compute_pages", store=True)
    last_page = fields.Integer(compute="_compute_pages", store=True)
    color = fields.Integer(related="journal_id.color")

    _doi_unique = models.Constraint("unique (doi)", "This DOI is already used by another article.")
    _page_count_positive = models.Constraint("check (page_count > 0)", "An article has at least one page.")

    # ------------------------------------------------------------ compute
    @api.depends("code", "name")
    def _compute_display_name(self):
        for article in self:
            article.display_name = f"{article.code} {article.name}" if article.code else article.name or ""

    @api.depends("author_ids.partner_id.name", "author_ids.sequence", "author_ids.is_corresponding")
    def _compute_authors(self):
        for article in self:
            authors = article.author_ids.sorted("sequence")
            article.author_names = ", ".join(name for name in authors.mapped("partner_id.name") if name)
            article.corresponding_id = (authors.filtered("is_corresponding") or authors)[:1].partner_id

    @api.depends(
        "issue_id.start_page",
        "issue_id.article_ids.position",
        "issue_id.article_ids.page_count",
        "issue_id.article_ids.stage",
        "issue_id.journal_id.start_on_right",
    )
    def _compute_pages(self):
        """Nomor halaman mengalir mengikuti urutan naskah. Menggeser satu naskah menggeser semua setelahnya."""
        self.first_page = self.last_page = 0
        for issue in self.issue_id:
            page = issue.start_page
            for article in issue._ordered_articles():
                if issue.journal_id.start_on_right and page % 2 == 0:
                    page += 1
                article.first_page = page
                article.last_page = page + article.page_count - 1
                page = article.last_page + 1

    @api.depends("author_ids", "name", "issue_id", "first_page", "last_page", "doi")
    def _compute_citation(self):
        """Sitasi gaya APA 7, siap disalin ke halaman judul."""
        for article in self:
            issue = article.issue_id
            names = [apa_name(author.partner_id.name) for author in article.author_ids.sorted("sequence") if author.partner_id.name]
            # APA 7 memakai & dan koma sebelum nama terakhir, termasuk untuk dua penulis
            who = f"{', '.join(names[:-1])}, & {names[-1]}" if len(names) > 1 else "".join(names)
            parts = [f"{who} ({issue.year or 'in press'}).", f"{(article.name or '').rstrip('.')}."]
            if issue:
                parts.append(f"{issue.journal_id.name}, {issue.volume}({issue.number}), {article.first_page}–{article.last_page}.")
            if article.doi:
                parts.append(f"https://doi.org/{article.doi}")
            article.citation = " ".join(parts)

    @api.model
    def _group_expand_stage(self, stages, domain):
        """Kolom papan selalu lengkap dan berurutan, walau tahapnya sedang kosong."""
        return [key for key, _label in STAGES if key != "withdrawn"]

    # ------------------------------------------------------------ aturan
    @api.constrains("issue_id", "journal_id")
    def _check_issue(self):
        for article in self.filtered("issue_id"):
            if article.issue_id.journal_id != article.journal_id:
                raise ValidationError(self.env._("%s belongs to another journal.", article.issue_id.name))

    @api.constrains("doi")
    def _check_doi(self):
        for article in self.filtered("doi"):
            if not re.fullmatch(r"10\.\d{4,9}/\S+", article.doi):
                raise ValidationError(self.env._("A DOI looks like 10.12345/jti.v8i1.120, without https://doi.org/."))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("stage", "accepted") != "accepted":
                raise UserError(self.env._("A new article always starts as Accepted."))
            if not vals.get("code"):
                vals["code"] = self.env["ir.sequence"].next_by_code("jurnal.article")
            self._check_open_issue(self.env["jurnal.issue"].browse(vals.get("issue_id") or []))
        return super().create(vals_list)

    def write(self, vals):
        """Satu pintu untuk pindah tahap. Menyeret kartu di papan menjalankan aturan yang sama dengan tombol."""
        moving, old = self.browse(), {}
        if "stage" in vals:
            moving = self.filtered(lambda a: a.stage != vals["stage"])
            for article in moving:
                article._check_stage_change(vals["stage"])
                old[article.id] = article.stage
        if {"issue_id", "position", "page_count", "journal_id", "name", "doi"} & vals.keys():
            published = self.filtered(lambda a: a.stage == "published")
            if published:
                raise UserError(self.env._("%s is published. Publish a correction instead of changing it.", published[0].display_name))
        if "issue_id" in vals or "position" in vals:
            if not self._is_manager():
                raise UserError(self.env._("Only the managing editor can change the content of an issue."))
            self._check_open_issue(self.env["jurnal.issue"].browse(vals.get("issue_id") or []))
        result = super().write(vals)
        for article in moving:
            article._on_stage_changed(old[article.id])
        return result

    @api.ondelete(at_uninstall=False)
    def _unlink_if_not_started(self):
        if self.filtered(lambda a: a.stage not in ("accepted", "withdrawn")):
            raise UserError(self.env._("Only new or withdrawn articles can be deleted."))

    @api.model
    def _is_manager(self):
        return self.env.su or self.env.user.has_group("jurnal_base.group_jurnal_manager")

    def _check_open_issue(self, issue):
        if issue.state == "published":
            raise UserError(self.env._("%s is already published.", issue.name))

    def _check_stage_change(self, new):
        """Diperluas modul lain untuk menambah syarat pindah tahap."""
        self.ensure_one()
        labels = dict(self._fields["stage"]._description_selection(self.env))
        if new not in MOVES[self.stage]:
            raise UserError(self.env._("%(article)s cannot go from %(old)s to %(new)s.", article=self.display_name, old=labels[self.stage], new=labels[new]))
        if "withdrawn" in (new, self.stage) and not self._is_manager():
            raise UserError(self.env._("Only the managing editor can withdraw or restore an article."))
        if new == "published" and self.issue_id.state != "published":
            raise UserError(self.env._("Articles are published together with their issue."))

    def _on_stage_changed(self, old):
        """Diperluas modul lain, misalnya membuat pekerjaan produksi."""
        self.ensure_one()
        if self.stage == "ready" and not self.doi:
            self.action_generate_doi()

    # ------------------------------------------------------------ tombol
    def action_generate_doi(self):
        for article in self.filtered(lambda a: a.issue_id and a.journal_id.doi_prefix):
            issue = article.issue_id
            number = re.sub(r"\D", "", article.code or "") or article.id
            article.doi = f"{article.journal_id.doi_prefix}/{article.journal_id.code.lower()}.v{issue.volume}i{issue.number}.{number}"

    def action_withdraw(self):
        self.write({"stage": "withdrawn"})

    def action_restore(self):
        self.write({"stage": "accepted"})


def apa_name(name):
    """'Rina Kusuma Wardani' menjadi 'Wardani, R. K.'. Nama satu kata, yang umum di Indonesia, dibiarkan utuh."""
    *first, last = name.split()
    return f"{last}, {' '.join(f'{part[0].upper()}.' for part in first)}" if first else last
