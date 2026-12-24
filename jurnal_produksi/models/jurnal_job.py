from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

from .jurnal_member import KINDS


class JurnalJob(models.Model):
    _name = "jurnal.job"
    _description = "Production Job"
    _inherit = ["mail.thread"]
    _order = "date_deadline, id"

    name = fields.Char(compute="_compute_name", store=True)
    article_id = fields.Many2one("jurnal.article", required=True, ondelete="cascade", index=True)
    journal_id = fields.Many2one(related="article_id.journal_id", store=True)
    issue_id = fields.Many2one(related="article_id.issue_id", store=True)
    company_id = fields.Many2one(related="article_id.company_id", store=True)
    color = fields.Integer(related="journal_id.color")
    priority = fields.Selection(related="article_id.priority")
    kind = fields.Selection(KINDS, required=True)
    round = fields.Integer(default=1, readonly=True)
    user_id = fields.Many2one("res.users", string="Assigned To", index=True, tracking=True, domain=[("share", "=", False)])
    state = fields.Selection(
        [("todo", "To Do"), ("doing", "In Progress"), ("done", "Done"), ("cancelled", "Cancelled")],
        default="todo",
        required=True,
        tracking=True,
        index=True,
        group_expand="_group_expand_state",
    )
    pages = fields.Integer(compute="_compute_pages", store=True)
    date_start = fields.Date(string="Start", required=True, default=fields.Date.context_today)
    date_deadline = fields.Date(string="Deadline", required=True, default=fields.Date.context_today, tracking=True)
    done_on = fields.Date(readonly=True)
    is_late = fields.Boolean(compute="_compute_is_late", search="_search_is_late")

    _dates_in_order = models.Constraint("check (date_deadline >= date_start)", "The deadline cannot be before the start.")

    @api.depends("article_id.code", "kind", "round")
    def _compute_name(self):
        labels = dict(self._fields["kind"].selection)
        for job in self:
            job.name = f"{labels.get(job.kind, '')} {job.article_id.code or ''}" + (f" #{job.round}" if job.round > 1 else "")

    @api.depends("article_id.page_count")
    def _compute_pages(self):
        for job in self:
            # Setelah selesai, jumlah halaman dibekukan karena menjadi dasar honor
            job.pages = job.pages if job.state == "done" and job.pages else job.article_id.page_count

    @api.depends("date_deadline", "state")
    def _compute_is_late(self):
        today = fields.Date.context_today(self)
        for job in self:
            job.is_late = job.state in ("todo", "doing") and bool(job.date_deadline) and job.date_deadline < today

    def _search_is_late(self, operator, value):
        if operator != "in":
            return NotImplemented
        late = [("state", "in", ("todo", "doing")), ("date_deadline", "<", fields.Date.context_today(self))]
        return late if True in value else ["!", "&", *late]

    @api.model
    def _group_expand_state(self, states, domain):
        return ["todo", "doing", "done"]

    @api.constrains("user_id", "kind")
    def _check_skill(self):
        for job in self.filtered(lambda j: j.user_id and j.state in ("todo", "doing")):
            if not self.env["jurnal.member"].sudo().search_count([("user_id", "=", job.user_id.id), (f"does_{job.kind}", "=", True)], limit=1):
                labels = dict(self._fields["kind"]._description_selection(self.env))
                raise ValidationError(self.env._("%(user)s does not do %(kind)s.", user=job.user_id.name, kind=labels[job.kind].lower()))

    def write(self, vals):
        """Pembagian kerja milik redaktur. Staf hanya bisa memulai pekerjaannya sendiri di sini."""
        if not self.env.su:
            manager = self.env["jurnal.article"]._is_manager()
            starting = vals.get("state") == "doing" and set(vals) == {"state"} and all(job.user_id == self.env.user and job.state == "todo" for job in self)
            if "state" in vals and vals["state"] != "doing":
                raise UserError(self.env._("A job is finished by moving its article to the next stage."))
            if not manager and not starting and {"user_id", "date_start", "date_deadline", "state", "kind", "article_id"} & vals.keys():
                raise UserError(self.env._("Only the managing editor can change the planning."))
        return super().write(vals)

    # ------------------------------------------------------------ dipakai alur naskah
    @api.model
    def _open_for(self, article, kind):
        """Buat pekerjaan untuk tahap baru. Putaran perbaikan kembali ke orang yang sama, selain itu ke antrean terpendek."""
        jobs = self.sudo()
        earlier = jobs.search([("article_id", "=", article.id), ("kind", "=", kind), ("state", "=", "done")], order="round desc, id desc", limit=1)
        Member = self.env["jurnal.member"].sudo()
        company = article.company_id
        member = (
            Member.search([("user_id", "=", earlier.user_id.id), (f"does_{kind}", "=", True), ("company_id", "=", company.id)], limit=1) if earlier else Member
        )
        member = member or Member._suggest(kind, company)
        today = fields.Date.context_today(self)
        start = today
        if member and article.priority != "1":  # naskah mendesak tidak ikut antre
            busy = jobs.search(
                [("user_id", "=", member.user_id.id), ("state", "in", ("todo", "doing")), ("date_deadline", ">=", today)], order="date_deadline desc", limit=1
            )
            if busy:
                start = busy.date_deadline + timedelta(days=1)
        days = article.journal_id.proof_days if kind == "proof" else member._days_for(article.page_count) if member else 3
        start, end = Member._plan(company, today if kind == "proof" else start, days)
        return jobs.create(
            {"article_id": article.id, "kind": kind, "user_id": member.user_id.id, "round": earlier.round + 1, "date_start": start, "date_deadline": end}
        )

    def _finish(self, state="done"):
        self.sudo().write({"state": state, "done_on": fields.Date.context_today(self) if state == "done" else False})

    # ------------------------------------------------------------ tombol
    def action_start(self):
        self.write({"state": "doing"})

    def action_open_article(self):
        self.ensure_one()
        return {"type": "ir.actions.act_window", "res_model": "jurnal.article", "res_id": self.article_id.id, "views": [[False, "form"]]}

    # ------------------------------------------------------------ linimasa
    @api.model
    def get_timeline_data(self, start, days):
        """Data satu layar linimasa. Aturan akses tetap berlaku karena dibaca sebagai pengguna yang membuka."""
        start = fields.Date.to_date(start)
        days = min(max(int(days), 7), 62)
        end = start + timedelta(days=days - 1)
        company = self.env.company
        is_work_day = self.env["jurnal.member"]._work_days(company)
        jobs = self.search(
            [("date_start", "<=", end), ("date_deadline", ">=", start), ("state", "in", ("todo", "doing", "done")), ("company_id", "=", company.id)]
        )
        members = self.env["jurnal.member"].search([("company_id", "=", company.id)])
        return {
            "today": fields.Date.context_today(self),
            "can_plan": self.env["jurnal.article"]._is_manager(),
            "days": [{"date": day, "off": not is_work_day(day)} for day in (start + timedelta(days=offset) for offset in range(days))],
            "members": [
                {
                    "id": member.user_id.id,
                    "name": member.user_id.name,
                    "kinds": [kind for kind, _label in KINDS if member[f"does_{kind}"]],
                    "open_pages": member.open_pages,
                    "load_days": round(member.load_days, 1),
                }
                for member in members
            ],
            "jobs": [
                {
                    "id": job.id,
                    "user_id": job.user_id.id,
                    "article_id": job.article_id.id,
                    "code": job.article_id.code,
                    "title": job.article_id.name,
                    "kind": job.kind,
                    "state": job.state,
                    "start": job.date_start,
                    # Yang sudah selesai digambar sampai hari selesainya, bukan sampai tenggatnya
                    "end": max(job.date_start, job.done_on) if job.done_on else job.date_deadline,
                    "pages": job.pages,
                    "late": job.is_late,
                    "round": job.round,
                }
                for job in jobs
            ],
        }

    def reschedule(self, user_id, start, deadline):
        self.ensure_one()
        if self.state not in ("todo", "doing"):
            raise UserError(self.env._("This job is already finished."))
        self.write({"user_id": user_id, "date_start": start, "date_deadline": deadline})
