import base64
import binascii
import hashlib
from datetime import timedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import format_list

from ..tools import preflight

MAX_SIZE = 30 * 1024 * 1024


class JurnalGalley(models.Model):
    _name = "jurnal.galley"
    _description = "Proof"
    _inherit = ["portal.mixin", "mail.thread"]
    _order = "article_id, version desc"

    article_id = fields.Many2one("jurnal.article", required=True, ondelete="cascade", index=True)
    journal_id = fields.Many2one(related="article_id.journal_id", store=True)
    company_id = fields.Many2one(related="article_id.company_id", store=True)
    partner_id = fields.Many2one(related="article_id.corresponding_id", string="Author")
    version = fields.Integer(readonly=True, copy=False)
    pdf = fields.Binary(string="PDF", attachment=True, required=True)
    pdf_name = fields.Char()
    latex_log = fields.Binary(string="LaTeX Log", attachment=True, help="The .log file. Used to find undefined citations and lines that run into the margin.")
    latex_log_name = fields.Char()
    checksum = fields.Char(readonly=True, copy=False)
    page_count = fields.Integer(string="Pages", readonly=True)
    check_ids = fields.One2many("jurnal.check", "galley_id", string="Checks")
    check_state = fields.Selection(
        [("todo", "To Check"), ("pass", "Passed"), ("fail", "Failed")], string="Check Result", compute="_compute_check_state", store=True
    )
    mark_ids = fields.One2many("jurnal.mark", "galley_id", string="Corrections")
    open_mark_count = fields.Integer(compute="_compute_open_mark_count")
    state = fields.Selection(
        [("draft", "Draft"), ("sent", "With Author"), ("corrections", "Corrections"), ("approved", "Approved"), ("replaced", "Replaced")],
        default="draft",
        required=True,
        readonly=True,
        copy=False,
        tracking=True,
    )
    sent_on = fields.Date(readonly=True, copy=False)
    answer_due = fields.Date(readonly=True, copy=False)
    answered_on = fields.Date(readonly=True, copy=False)
    answered_by_id = fields.Many2one("res.partner", readonly=True, copy=False)
    answer_note = fields.Text(readonly=True, copy=False)

    _version_unique = models.Constraint("unique (article_id, version)", "This proof version already exists.")

    # ------------------------------------------------------------ compute
    @api.depends("article_id.code", "version")
    def _compute_display_name(self):
        for galley in self:
            galley.display_name = f"{galley.article_id.code or ''} v{galley.version}"

    def _compute_access_url(self):
        result = super()._compute_access_url()
        for galley in self:
            galley.access_url = f"/my/proofs/{galley.id}"
        return result

    @api.depends("check_ids.result")
    def _compute_check_state(self):
        for galley in self:
            results = set(galley.check_ids.mapped("result"))
            galley.check_state = "fail" if "fail" in results else "todo" if "todo" in results else "pass"

    @api.depends("mark_ids.state")
    def _compute_open_mark_count(self):
        for galley in self:
            galley.open_mark_count = len(galley.mark_ids.filtered(lambda m: m.state == "open"))

    # ------------------------------------------------------------ unggah
    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not self.env.su and vals.get("state", "draft") != "draft":
                raise UserError(self.env._("A new proof always starts as a draft."))
            article = self.env["jurnal.article"].browse(vals["article_id"])
            if article.stage != "layout":
                raise UserError(self.env._("A proof can only be uploaded while the article is in layout."))
            article._check_job_owner()
            latest = article.sudo().galley_ids[:1]
            info, checksum = self._read_file(vals.get("pdf"))
            if latest.checksum == checksum:
                raise UserError(self.env._("This is the same file as version %s.", latest.version))
            vals.update(version=latest.version + 1, page_count=info["pages"], checksum=checksum)
        galleys = super().create(vals_list)
        for galley in galleys:
            others = galley.article_id.sudo().galley_ids - galley
            others.filtered(lambda g: g.state in ("draft", "sent")).write({"state": "replaced"})
            galley.sudo()._run_checks()
            # Jumlah halaman asli menggantikan perkiraan, jadi nomor halaman seluruh edisi ikut bergeser
            galley.article_id.sudo().page_count = galley.page_count
        return galleys

    def write(self, vals):
        if not self.env.su:
            if {"state", "version", "checksum", "page_count", "article_id", "sent_on", "answered_on", "check_ids"} & vals.keys():
                raise UserError(self.env._("The status of a proof follows the workflow buttons."))
            if {"pdf", "latex_log"} & vals.keys():
                raise UserError(self.env._("Upload a new version instead of replacing the file. The author may have commented on this one."))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_if_draft(self):
        if self.filtered(lambda g: g.state != "draft"):
            raise UserError(self.env._("Only a draft proof can be deleted."))

    def _read_file(self, data):
        try:
            content = base64.b64decode(data or b"", validate=False)
        except (binascii.Error, ValueError):
            content = b""
        if len(content) > MAX_SIZE:
            raise ValidationError(self.env._("The PDF is larger than 30 MB. Compress the figures first."))
        try:
            return preflight.read_pdf(content), hashlib.sha256(content).hexdigest()
        except ValueError as error:
            raise ValidationError(self.env._("This file cannot be read as a PDF. It may be damaged or protected by a password.")) from error

    # ------------------------------------------------------------ pemeriksaan
    def action_run_checks(self):
        """Periksa ulang, misalnya setelah ukuran halaman jurnal diperbaiki. Centang manual ikut diulang."""
        if self.filtered(lambda g: g.state != "draft"):
            raise UserError(self.env._("Only a draft proof can be checked again."))
        for galley in self.with_context(lang=self.env.user.lang):
            galley.sudo()._run_checks()

    def _run_checks(self):
        """Isi ulang daftar periksa: bagian otomatis dari berkas, bagian manual dari templat jurnal."""
        self.ensure_one()
        info, _checksum = self._read_file(self.pdf)
        journal = self.journal_id
        size = self.env._("%(width)s x %(height)s mm", width=journal.trim_width, height=journal.trim_height)
        wrong = preflight.wrong_size_pages(info["sizes"], journal.trim_width, journal.trim_height)
        lines = [
            (
                self.env._("Page size"),
                "fail" if wrong else "pass",
                self.env._("Pages %(pages)s are not %(size)s", pages=self._join(wrong), size=size) if wrong else size,
            ),
            (self.env._("Fonts embedded"), "fail" if info["missing_fonts"] else "pass", self._join(info["missing_fonts"])),
            (self.env._("Title in PDF properties"), "pass" if info["title"] else "warning", info["title"] or self.env._("Set pdftitle in hyperref")),
        ]
        if self.latex_log:
            log = preflight.read_latex_log(base64.b64decode(self.latex_log))
            undefined = log["citations"] + log["references"]
            widest, line = max(log["overfull"], default=(0, ""))
            lines += [
                (self.env._("LaTeX errors"), "fail" if log["errors"] else "pass", log["errors"][0] if log["errors"] else ""),
                (
                    self.env._("Citations and references"),
                    "fail" if undefined else "pass",
                    self.env._("Undefined: %s", self._join(undefined)) if undefined else "",
                ),
                (
                    self.env._("Lines inside the margin"),
                    "warning" if log["overfull"] else "pass",
                    self.env._(
                        "%(count)s lines are too wide, the worst by %(width)s pt at line %(line)s",
                        count=len(log["overfull"]),
                        width=widest,
                        line=max(log["overfull"])[1],
                    )
                    if log["overfull"]
                    else "",
                ),
            ]
        manual = self.env["jurnal.check.template"].search(["|", ("journal_ids", "=", False), ("journal_ids", "in", journal.ids)])
        self.check_ids.unlink()
        self.check_ids = [
            fields.Command.create({"sequence": index, "name": name, "result": result, "detail": detail}) for index, (name, result, detail) in enumerate(lines)
        ] + [fields.Command.create({"sequence": 100 + item.sequence, "name": item.name, "is_manual": True}) for item in manual]

    def _join(self, items):
        items = [str(item) for item in items]
        return format_list(self.env, items[:6]) + ("…" if len(items) > 6 else "") if items else ""

    def _check_sendable(self):
        self.ensure_one()
        failed = self.check_ids.filtered(lambda c: c.result in ("fail", "todo"))
        if failed:
            raise UserError(self.env._("Finish these checks before sending the proof:\n%s", "\n".join(f"- {check.name}" for check in failed)))
        if not self.partner_id.email:
            raise UserError(self.env._("The corresponding author has no email address."))

    # ------------------------------------------------------------ alur
    def action_check_all(self):
        self.check_ids.filtered(lambda c: c.result == "todo").action_pass()

    def action_send(self):
        """Mengirim berarti memindahkan naskah ke tahap Author Proof. Syaratnya diperiksa di naskah."""
        for galley in self:
            if galley != galley.article_id.current_galley_id or galley.state != "draft":
                raise UserError(self.env._("Only the latest draft proof can be sent."))
            galley.article_id.write({"stage": "proof"})

    def _send_to_author(self):
        self.ensure_one()
        today = fields.Date.context_today(self)
        self._portal_ensure_token()
        self.sudo().write(
            {
                "state": "sent",
                "sent_on": today,
                "answer_due": self.env["jurnal.member"]._plan(self.company_id, today + timedelta(days=1), self.journal_id.proof_days)[1],
            }
        )
        self.env.ref("jurnal_produksi.mail_template_proof").sudo().send_mail(self.id)

    def _answer(self, partner, approve, note=""):
        """Jawaban penulis dari portal, atau redaktur atas nama penulis."""
        self.ensure_one()
        if self.state != "sent":
            raise UserError(self.env._("This proof has already been answered or replaced."))
        if approve and self.open_mark_count:
            raise UserError(self.env._("Remove your corrections first, or send them to the layout editor."))
        if not approve and not self.open_mark_count and not note:
            raise UserError(self.env._("Mark at least one correction on the page, or write a note."))
        self.sudo().write(
            {
                "state": "approved" if approve else "corrections",
                "answered_on": fields.Date.context_today(self),
                "answered_by_id": partner.id,
                "answer_note": note,
            }
        )
        self.article_id.sudo().write({"stage": "ready" if approve else "layout"})
        if approve:
            body = self.env._("Proof v%s approved.", self.version)
        else:
            body = self.env._("Proof v%(version)s: %(count)s corrections.", version=self.version, count=self.open_mark_count)
        self.article_id.sudo().message_post(body=f"{body} {note}".strip(), author_id=partner.id, subtype_xmlid="mail.mt_comment", message_type="comment")

    def action_approve_for_author(self):
        """Dipakai bila penulis menjawab lewat jalur lain, misalnya WhatsApp. Nama redaktur tetap tercatat."""
        if not self.env["jurnal.article"]._is_manager():
            raise UserError(self.env._("Only the managing editor can approve on behalf of the author."))
        self._answer(self.env.user.partner_id, True, self.env._("Approved on behalf of the author."))

    def action_preview_portal(self):
        self.ensure_one()
        return {"type": "ir.actions.act_url", "url": self.get_portal_url(), "target": "new"}

    @api.model
    def _cron_remind_authors(self):
        """Satu pengingat saat tenggat tiba, bukan setiap hari, supaya penulis tidak merasa dikejar."""
        template = self.env.ref("jurnal_produksi.mail_template_proof_reminder")
        for galley in self.search([("state", "=", "sent"), ("answer_due", "=", fields.Date.context_today(self))]):
            template.send_mail(galley.id)
            galley.article_id.message_post(body=self.env._("Reminder sent to the author."))
