from odoo import models


class IrHttp(models.AbstractModel):
    _inherit = "ir.http"

    @classmethod
    def _get_translation_frontend_modules_name(cls):
        """Tanpa ini, teks di dalam JavaScript portal tetap berbahasa Inggris."""
        return [*super()._get_translation_frontend_modules_name(), "jurnal_portal_penulis"]
