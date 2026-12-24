import math
from datetime import timedelta

from odoo import api, fields, models


class JurnalIssue(models.Model):
    _inherit = "jurnal.issue"

    forecast_date = fields.Date(
        string="Expected Ready", compute="_compute_forecast_date", help="Based on the current queue and the pages each person finishes in a day."
    )
    is_at_risk = fields.Boolean(compute="_compute_forecast_date")

    @api.depends("article_ids.stage", "article_ids.page_count", "article_ids.date_deadline", "planned_date", "state")
    def _compute_forecast_date(self):
        """Tenggat pekerjaan yang sedang berjalan, ditambah hari kerja untuk tahap yang belum dimulai."""
        today = fields.Date.context_today(self)
        Member = self.env["jurnal.member"].sudo()
        for issue in self:
            waiting = issue.article_ids.filtered(lambda a: a.stage in ("accepted", "copyedit", "layout", "proof"))
            if issue.state == "published" or not waiting:
                issue.forecast_date, issue.is_at_risk = False, False
                continue
            team = Member.search([("company_id", "=", issue.company_id.id)])
            speed = {}
            for kind in ("copyedit", "layout"):
                speeds = team.filtered(f"does_{kind}").mapped("pages_per_day")
                speed[kind] = sum(speeds) / len(speeds) if speeds else 6
            finish = today
            for article in waiting:
                days = 0 if article.stage == "proof" else issue.journal_id.proof_days
                if article.stage == "accepted":
                    days += math.ceil(article.page_count / speed["copyedit"])
                if article.stage in ("accepted", "copyedit"):
                    days += math.ceil(article.page_count / speed["layout"])
                end = max(article.date_deadline or today, today)
                if days:
                    end = Member._plan(issue.company_id, end + timedelta(days=1), days)[1]
                finish = max(finish, end)
            issue.forecast_date = finish
            issue.is_at_risk = finish > issue.planned_date

    def get_flatplan_data(self):
        """Data layar susunan halaman. Gambar halaman diambil peramban langsung dari PDF bukti cetak."""
        self.ensure_one()
        return {
            "issue": {
                **self.read(["name", "theme", "state", "start_page", "page_total", "planned_date", "progress", "color"])[0],
                "ratio": self.journal_id.trim_width / self.journal_id.trim_height,
            },
            "can_edit": self.env["jurnal.article"]._is_manager() and self.state != "published",
            "articles": [
                {
                    "id": article.id,
                    "code": article.code,
                    "name": article.name,
                    "authors": article.author_names or "",
                    "section": article.section,
                    "stage": article.stage,
                    "first": article.first_page,
                    "last": article.last_page,
                    "galley_id": article.current_galley_id.id,
                    "late": article.is_late,
                }
                for article in self._ordered_articles()
            ],
            "issues": self.search_read([("company_id", "=", self.company_id.id)], ["name"], limit=30),
        }

    def action_flatplan(self):
        self.ensure_one()
        action = self.env["ir.actions.actions"]._for_xml_id("jurnal_produksi.action_jurnal_flatplan")
        return {**action, "params": {"issue_id": self.id}}
