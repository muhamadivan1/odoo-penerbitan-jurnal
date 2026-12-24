from odoo import fields, models


class JurnalArticle(models.Model):
    _inherit = "jurnal.article"

    ojs_id = fields.Integer(string="OJS Number", readonly=True, copy=False, index=True)
    ojs_link = fields.Char(readonly=True, copy=False)
    ojs_title = fields.Char(readonly=True, copy=False)

    _ojs_unique = models.UniqueIndex("(journal_id, ojs_id) WHERE ojs_id IS NOT NULL AND ojs_id != 0", "This OJS article was already imported.")

    def _ojs_update(self, vals):
        """Sebelum layout, metadata mengikuti OJS. Sesudahnya hanya dicatat, karena judulnya sudah ada di PDF."""
        self.ensure_one()
        if self.stage in ("accepted", "copyedit"):
            changes = {key: vals[key] for key in ("name", "abstract", "keywords", "ojs_title", "ojs_link") if (self[key] or "") != (vals[key] or "")}
            if changes:
                self.write(changes)
            return bool(changes)
        if vals["ojs_title"] != self.ojs_title:
            self.ojs_title = vals["ojs_title"]
            self.message_post(body=self.env._("The title changed in OJS after layout started: %s", vals["ojs_title"]), subtype_xmlid="mail.mt_comment")
            return True
        return False

    def action_open_ojs(self):
        self.ensure_one()
        return {"type": "ir.actions.act_url", "url": self.ojs_link, "target": "new"}
