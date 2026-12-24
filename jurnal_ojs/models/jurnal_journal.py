import logging

from odoo import api, fields, models
from odoo.exceptions import UserError
from odoo.tools import email_normalize
from odoo.tools.mail import html_to_inner_content

from ..tools.ojs_client import OjsClient, OjsError, localized

_logger = logging.getLogger(__name__)


class JurnalJournal(models.Model):
    _inherit = "jurnal.journal"

    ojs_url = fields.Char(string="OJS Address", help="Address of the journal in OJS, for example https://journal.example.ac.id/index.php/jti")
    ojs_token = fields.Char(string="API Key", groups="jurnal_base.group_jurnal_manager", copy=False, help="From your OJS profile, tab API Key.")
    ojs_synced_on = fields.Datetime(string="Last Sync", readonly=True, copy=False)

    def write(self, vals):
        # Kunci lama tidak boleh ikut terkirim ke alamat baru
        if vals.get("ojs_url") and "ojs_token" not in vals and self.sudo().filtered(lambda j: j.ojs_token and j.ojs_url != vals["ojs_url"]):
            vals = {**vals, "ojs_token": False}
        return super().write(vals)

    def _ojs_message(self, reason):
        return {
            "url": self.env._("The OJS address must start with https://."),
            "offline": self.env._("OJS cannot be reached. Check the address and try again."),
            "token": self.env._("OJS refused the API key. Create a new one in your OJS profile."),
        }.get(reason, self.env._("OJS sent an answer that could not be read. Check the address of the journal."))

    def action_ojs_sync(self):
        self.ensure_one()
        self.check_access("write")
        if not self.sudo().ojs_token or not self.ojs_url:
            raise UserError(self.env._("Fill in the OJS address and API key first."))
        try:
            created, updated = self._ojs_sync()
        except OjsError as error:
            raise UserError(self._ojs_message(str(error))) from error
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "type": "success",
                "message": self.env._("%(created)s new articles, %(updated)s updated.", created=created, updated=updated),
                "next": {"type": "ir.actions.client", "tag": "soft_reload"},
            },
        }

    def _ojs_sync(self):
        """Aman dijalankan berulang. Naskah dikenali dari nomor OJS-nya, bukan dari judul."""
        self.ensure_one()
        client = OjsClient(self.ojs_url, self.sudo().ojs_token)
        Article = self.env["jurnal.article"].sudo()
        known = {article.ojs_id: article for article in Article.search([("journal_id", "=", self.id), ("ojs_id", "!=", False)])}
        created = updated = 0
        for submission in client.accepted_submissions():
            vals = self._ojs_article_vals(submission, client.publication(submission))
            article = known.get(vals["ojs_id"])
            if article:
                updated += article._ojs_update(vals)
            else:
                authors = vals.pop("authors")
                known[vals["ojs_id"]] = Article.create({**vals, "journal_id": self.id, "author_ids": [fields.Command.create(author) for author in authors]})
                created += 1
        self.sudo().ojs_synced_on = fields.Datetime.now()
        return created, updated

    def _ojs_article_vals(self, submission, publication):
        locale = publication.get("locale") or submission.get("locale") or "id"
        title = html_to_inner_content(localized(publication.get("fullTitle") or publication.get("title"), locale)).strip()
        keywords = localized(publication.get("keywords"), locale)
        authors, seen = [], set()
        for index, author in enumerate(publication.get("authors") or []):
            partner = self._ojs_partner(author, locale)
            if partner and partner.id not in seen:
                seen.add(partner.id)
                authors.append(
                    {
                        "partner_id": partner.id,
                        "sequence": index,
                        "affiliation": localized(author.get("affiliation"), locale),
                        "orcid": author.get("orcid") or False,
                        "is_corresponding": author.get("id") == publication.get("primaryContactId"),
                    }
                )
        return {
            "ojs_id": int(submission["id"]),
            "ojs_link": submission.get("urlWorkflow") if str(submission.get("urlWorkflow") or "").startswith(("https://", "http://")) else False,
            "ojs_title": title,
            "name": title or self.env._("Untitled"),
            "abstract": html_to_inner_content(localized(publication.get("abstract"), locale)).strip(),
            "keywords": ", ".join(str(word) for word in keywords) if isinstance(keywords, list) else keywords,
            "language": "en" if locale.startswith("en") else "id",
            "authors": authors,
        }

    def _ojs_partner(self, author, locale):
        """Kontak dicocokkan lewat email. Nama yang sudah ada di Odoo tidak ditimpa."""
        Partner = self.env["res.partner"].sudo()
        email = email_normalize(author.get("email") or "")
        partner = Partner.search([("email_normalized", "=", email)], limit=1) if email else Partner
        name = author.get("fullName") or " ".join(filter(None, (localized(author.get("givenName"), locale), localized(author.get("familyName"), locale))))
        return partner or (Partner.create({"name": name, "email": email}) if name else Partner)

    @api.model
    def _cron_ojs_sync(self):
        """Satu jurnal yang gagal tidak menghentikan jurnal lain."""
        for journal in self.search([("ojs_url", "!=", False)]).filtered(lambda j: j.sudo().ojs_token):
            try:
                with self.env.cr.savepoint():
                    journal._ojs_sync()
            except OjsError as error:
                _logger.warning("OJS sync of %s failed: %s", journal.code, error)
                journal.message_post(body=journal._ojs_message(str(error)))
