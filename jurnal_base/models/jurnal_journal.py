import re

from odoo import api, fields, models
from odoo.exceptions import ValidationError


def valid_issn(issn):
    """Angka terakhir ISSN adalah angka pemeriksa: bobot 8 sampai 2, modulus 11, dan 10 ditulis X."""
    match = re.fullmatch(r"(\d{4})-(\d{3})([\dX])", issn or "")
    if not match:
        return False
    digits = match[1] + match[2]
    check = -sum(int(digit) * weight for digit, weight in zip(digits, range(8, 1, -1), strict=True)) % 11
    return match[3] == ("X" if check == 10 else str(check))


class JurnalJournal(models.Model):
    _name = "jurnal.journal"
    _description = "Journal"
    _inherit = ["mail.thread"]
    _order = "sequence, name"

    name = fields.Char(required=True, tracking=True)
    code = fields.Char(string="Short Name", required=True, help="Used in article numbers and DOIs, for example JTI.")
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    color = fields.Integer()
    company_id = fields.Many2one("res.company", string="Publisher", required=True, default=lambda self: self.env.company)
    editor_id = fields.Many2one("res.users", string="Managing Editor", default=lambda self: self.env.user, tracking=True)
    issn_print = fields.Char(string="p-ISSN")
    issn_online = fields.Char(string="e-ISSN")
    doi_prefix = fields.Char(string="DOI Prefix", help="Given by the DOI registration agency, for example 10.12345.")
    start_on_right = fields.Boolean(
        string="Start Articles on the Right", help="Every article starts on an odd page. A blank page is added before it when needed."
    )
    issue_ids = fields.One2many("jurnal.issue", "journal_id", string="Issues")
    article_ids = fields.One2many("jurnal.article", "journal_id", string="Articles")
    active_article_count = fields.Integer(compute="_compute_active_article_count")
    next_issue_id = fields.Many2one("jurnal.issue", compute="_compute_next_issue_id")

    _code_unique = models.Constraint("unique (code, company_id)", "The short name of a journal must be unique.")

    def _compute_active_article_count(self):
        groups = self.env["jurnal.article"]._read_group(
            [("journal_id", "in", self.ids), ("stage", "not in", ("published", "withdrawn"))], ["journal_id"], ["__count"]
        )
        counts = {journal.id: count for journal, count in groups}
        for journal in self:
            journal.active_article_count = counts.get(journal.id, 0)

    @api.depends("issue_ids.state", "issue_ids.planned_date")
    def _compute_next_issue_id(self):
        for journal in self:
            journal.next_issue_id = journal.issue_ids.filtered(lambda i: i.state != "published").sorted("planned_date")[:1]

    @api.constrains("issn_print", "issn_online")
    def _check_issn(self):
        for journal in self:
            for issn in filter(None, (journal.issn_print, journal.issn_online)):
                if not valid_issn(issn):
                    raise ValidationError(self.env._("%s is not a valid ISSN. Check the last digit.", issn))

    @api.constrains("doi_prefix")
    def _check_doi_prefix(self):
        for journal in self.filtered("doi_prefix"):
            if not re.fullmatch(r"10\.\d{4,9}", journal.doi_prefix):
                raise ValidationError(self.env._("A DOI prefix looks like 10.12345."))

    def action_view_articles(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id("jurnal_base.action_jurnal_article")
        return {**action, "context": {"search_default_journal_id": self.id, "default_journal_id": self.id}}
