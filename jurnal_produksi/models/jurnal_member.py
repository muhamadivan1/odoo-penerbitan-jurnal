import math
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import ValidationError

KINDS = [("copyedit", "Copyediting"), ("layout", "Layout"), ("proof", "Proofreading")]


class JurnalMember(models.Model):
    _name = "jurnal.member"
    _description = "Production Team Member"
    _order = "sequence, id"
    _rec_name = "user_id"

    user_id = fields.Many2one("res.users", required=True, ondelete="cascade", domain=[("share", "=", False)])
    sequence = fields.Integer(default=10)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one("res.company", required=True, default=lambda self: self.env.company)
    does_copyedit = fields.Boolean(string="Copyediting")
    does_layout = fields.Boolean(string="Layout")
    does_proof = fields.Boolean(string="Proofreading")
    pages_per_day = fields.Integer(default=6, required=True, help="Used to plan deadlines and to divide the work fairly.")
    open_pages = fields.Integer(compute="_compute_load")
    load_days = fields.Float(string="Days of Work", compute="_compute_load", digits=(6, 1))

    _user_unique = models.Constraint("unique (user_id, company_id)", "This person is already in the team.")
    _pages_positive = models.Constraint("check (pages_per_day > 0)", "Pages per day must be at least 1.")

    def _compute_load(self):
        jobs = self.env["jurnal.job"].sudo()
        for member in self:
            open_jobs = jobs.search([("user_id", "=", member.user_id.id), ("state", "in", ("todo", "doing")), ("company_id", "=", member.company_id.id)])
            member.open_pages = sum(open_jobs.mapped("pages"))
            member.load_days = member.open_pages / member.pages_per_day if member.pages_per_day else 0

    @api.constrains("does_copyedit", "does_layout", "does_proof")
    def _check_role(self):
        if self.filtered(lambda m: not (m.does_copyedit or m.does_layout or m.does_proof)):
            raise ValidationError(self.env._("Choose at least one kind of work."))

    @api.model
    def _suggest(self, kind, company):
        """Orang yang bisa mengerjakan dan antreannya paling pendek dalam hari, bukan dalam jumlah naskah."""
        members = self.sudo().search([(f"does_{kind}", "=", True), ("company_id", "=", company.id)])
        # Beban dihitung ulang, supaya memindahkan banyak naskah sekaligus tidak menumpuk di satu orang
        members.invalidate_recordset(["open_pages", "load_days"])
        return min(members, key=lambda m: (m.load_days, m.sequence, m.id), default=self.browse())

    @api.model
    def _work_days(self, company):
        """Hari kerja menurut kalender perusahaan, tanpa hari libur bersama."""
        calendar = company.resource_calendar_id
        weekdays = {int(day) for day in calendar.attendance_ids.mapped("dayofweek")} or set(range(5))
        leaves = (
            self.env["resource.calendar.leaves"]
            .sudo()
            .search([("resource_id", "=", False), ("calendar_id", "in", (False, calendar.id)), ("company_id", "in", (False, company.id))])
        )
        holidays = set()
        for leave in leaves:
            start = fields.Datetime.context_timestamp(leave, leave.date_from).date()
            end = fields.Datetime.context_timestamp(leave, leave.date_to).date()
            holidays |= {start + timedelta(days=offset) for offset in range((end - start).days + 1)}
        return lambda day: day.weekday() in weekdays and day not in holidays

    @api.model
    def _plan(self, company, start, days):
        """Tanggal mulai (digeser ke hari kerja) dan selesai setelah `days` hari kerja."""
        is_work_day = self._work_days(company)
        while not is_work_day(start):
            start += timedelta(days=1)
        end, left = start, max(days, 1) - 1
        while left:
            end += timedelta(days=1)
            left -= is_work_day(end)
        return start, end

    def _days_for(self, pages):
        self.ensure_one()
        return math.ceil(pages / self.pages_per_day)
