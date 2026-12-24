from datetime import timedelta

from odoo import api, fields, models

LEADING_WEEKS = 8


class JurnalHome(models.AbstractModel):
    _name = "jurnal.home"
    _description = "Journal Home"

    @api.model
    def get_data(self, issue_id=False):
        """Semua isi beranda dalam satu panggilan. Dibaca sebagai pengguna yang membuka, jadi aturan akses tetap berlaku."""
        Issue, Job = self.env["jurnal.issue"], self.env["jurnal.job"]
        today = fields.Date.context_today(self)
        company = [("company_id", "=", self.env.company.id)]
        issues = Issue.search([*company, ("state", "!=", "published")], order="planned_date, id", limit=6)
        issue = issues.filtered(lambda i: i.id == issue_id) or issues[:1]
        jobs = Job.search([("user_id", "=", self.env.uid), ("state", "in", ("todo", "doing"))], order="date_deadline, id", limit=8)
        return {
            "today": today,
            "issues": [{"id": i.id, "name": i.name} for i in issues],
            "issue": self._issue_data(issue, today) if issue else False,
            "jobs": [
                {
                    "id": job.id,
                    "article_id": job.article_id.id,
                    "code": job.article_id.code,
                    "title": job.article_id.name,
                    "kind": job.kind,
                    "state": job.state,
                    "pages": job.pages,
                    "days_left": (job.date_deadline - today).days,
                }
                for job in jobs
            ],
            "alerts": self._alerts(company, today),
            "counts": self._counts(company),
            "team": self._team() if self.env["jurnal.article"]._is_manager() else [],
            "weekly": self._weekly(company, today),
            "is_manager": self.env["jurnal.article"]._is_manager(),
        }

    def _issue_data(self, issue, today):
        articles = issue._ordered_articles()
        return {
            "id": issue.id,
            "name": issue.name,
            "journal": issue.journal_id.name,
            "code": issue.journal_id.code,
            "color": issue.color,
            "volume": issue.volume,
            "number": issue.number,
            "theme": issue.theme or "",
            "planned_date": issue.planned_date,
            "days_left": (issue.planned_date - today).days,
            "forecast_date": issue.forecast_date,
            "at_risk": issue.is_at_risk,
            "pages": issue.page_total,
            "ready": issue.ready_count,
            "count": issue.article_count,
            "articles": [{"id": a.id, "code": a.code, "name": a.name, "stage": a.stage, "pages": a.page_count, "late": a.is_late} for a in articles],
        }

    def _team(self):
        """Beban kerja dalam hari, bukan jumlah naskah, karena kecepatan setiap orang berbeda."""
        members = self.env["jurnal.member"].search([("company_id", "=", self.env.company.id)])
        return [{"id": m.user_id.id, "name": m.user_id.name, "pages": m.open_pages, "days": round(m.load_days, 1)} for m in members]

    def _alerts(self, company, today):
        """Hanya hal yang bisa ditindaklanjuti, dan hanya yang jumlahnya tidak nol."""
        manager = self.env["jurnal.article"]._is_manager()
        open_jobs = [*company, ("state", "in", ("todo", "doing"))]
        mine = [] if manager else [("user_id", "=", self.env.uid)]
        returned = [*company, ("stage", "=", "layout"), ("galley_state", "=", "corrections")]
        candidates = [
            ("late", "jurnal.job", [*open_jobs, *mine, ("date_deadline", "<", today)]),
            ("corrections", "jurnal.article", returned if manager else [*returned, ("assigned_id", "=", self.env.uid)]),
        ]
        if manager:
            candidates += [
                ("silent", "jurnal.galley", [*company, ("state", "=", "sent"), ("answer_due", "<", today)]),
                ("unassigned", "jurnal.job", [*open_jobs, ("user_id", "=", False)]),
                ("no_issue", "jurnal.article", [*company, ("issue_id", "=", False), ("stage", "not in", ("published", "withdrawn"))]),
                ("unpaid", "jurnal.article", [*company, ("apc_state", "in", ("open", "invoiced")), ("stage", "in", ("proof", "ready"))]),
            ]
        alerts = []
        for key, model, domain in candidates:
            count = self.env[model].search_count(domain)
            if count:
                alerts.append({"key": key, "model": model, "domain": domain, "count": count})
        return alerts

    def _counts(self, company):
        """Angka kecil di ikon menu."""
        Article = self.env["jurnal.article"]
        return {
            "work": self.env["jurnal.job"].search_count([("user_id", "=", self.env.uid), ("state", "in", ("todo", "doing"))]),
            "articles": Article.search_count([*company, ("stage", "not in", ("published", "withdrawn"))]),
            "proofs": self.env["jurnal.galley"].search_count([*company, ("state", "=", "sent")]),
            "apc": Article.search_count([*company, ("apc_state", "in", ("open", "invoiced")), ("stage", "!=", "withdrawn")]),
            "fees": self.env["jurnal.fee"].search_count([*company, ("state", "=", "open")]),
        }

    def _weekly(self, company, today):
        """Halaman yang selesai tiap minggu menurut jenis pekerjaan, delapan minggu terakhir termasuk minggu ini."""
        monday = today - timedelta(days=today.weekday())
        first = monday - timedelta(weeks=LEADING_WEEKS - 1)
        weeks = [first + timedelta(weeks=index) for index in range(LEADING_WEEKS)]
        series = {kind: [0] * LEADING_WEEKS for kind in ("copyedit", "layout", "proof")}
        for job in self.env["jurnal.job"].search([*company, ("state", "=", "done"), ("done_on", ">=", first), ("done_on", "<=", today)]):
            series[job.kind][(job.done_on - first).days // 7] += job.pages
        return {"weeks": weeks, "series": series}
