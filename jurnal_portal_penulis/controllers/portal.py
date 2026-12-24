from odoo import http
from odoo.exceptions import AccessError, MissingError, UserError, ValidationError
from odoo.http import request

from odoo.addons.portal.controllers.portal import CustomerPortal

MAX_TEXT = 2000
STEPS = ("accepted", "copyedit", "layout", "proof", "ready", "published")


class AuthorPortal(CustomerPortal):
    # ------------------------------------------------------------ akses
    def _my_articles(self):
        """Naskah tempat pengguna ini menjadi penulis. Pengguna portal tidak punya akses langsung ke model."""
        partner = request.env.user.partner_id
        return request.env["jurnal.article"].sudo().search([("author_ids.partner_id", "=", partner.id), ("stage", "!=", "withdrawn")], order="id desc")

    def _get_galley(self, galley_id, access_token=None):
        """Bukti cetak yang boleh dibuka: lewat tautan email, atau penulis naskahnya, atau staf produksi."""
        galley = request.env["jurnal.galley"].sudo().browse(galley_id).exists()
        if not galley or (galley.state == "draft" and not request.env.user._is_internal()):
            raise MissingError(request.env._("This proof does not exist."))
        if not request.env.user._is_public() and galley.article_id in self._my_articles():
            return galley
        return self._document_check_access("jurnal.galley", galley_id, access_token=access_token)

    def _get_writer(self, galley):
        return galley.partner_id if request.env.user._is_public() else request.env.user.partner_id

    # ------------------------------------------------------------ halaman
    def _prepare_home_portal_values(self, counters):
        values = super()._prepare_home_portal_values(counters)
        if "article_count" in counters:
            values["article_count"] = len(self._my_articles())
        return values

    @http.route("/my/articles", type="http", auth="user", website=True)
    def portal_my_articles(self, **kwargs):
        return request.render("jurnal_portal_penulis.portal_my_articles", {"articles": self._my_articles(), "steps": STEPS, "page_name": "jurnal_articles"})

    @http.route("/my/proofs/<int:galley_id>", type="http", auth="public", website=True)
    def portal_proof(self, galley_id, access_token=None, **kwargs):
        try:
            galley = self._get_galley(galley_id, access_token)
        except (AccessError, MissingError):
            return request.redirect("/my")
        return request.render(
            "jurnal_portal_penulis.portal_proof",
            {
                "galley": galley,
                "article": galley.article_id,
                "access_token": access_token or "",
                "error": request.session.pop("jurnal_proof_error", None),
                "page_name": "jurnal_proof",
            },
        )

    @http.route("/my/proofs/<int:galley_id>/pdf", type="http", auth="public")
    def portal_proof_pdf(self, galley_id, access_token=None, **kwargs):
        try:
            galley = self._get_galley(galley_id, access_token)
        except (AccessError, MissingError):
            return request.not_found()
        return request.env["ir.binary"]._get_stream_from(galley, "pdf", filename=f"{galley.display_name}.pdf").get_response(as_attachment=False)

    # ------------------------------------------------------------ koreksi
    def _marks(self, galley):
        return [{"id": m.id, "page": m.page, "x": m.x, "y": m.y, "body": m.body, "state": m.state, "answer": m.answer or ""} for m in galley.mark_ids.sorted()]

    @http.route("/my/proofs/<int:galley_id>/marks", type="jsonrpc", auth="public")
    def portal_marks(self, galley_id, access_token=None, add=None, remove=None):
        """Satu rute untuk membaca, menambah, dan menghapus koreksi. Selalu mengembalikan daftar terbaru."""
        galley = self._get_galley(galley_id, access_token)
        if (add or remove) and galley.state != "sent":
            raise UserError(request.env._("This proof has already been answered or replaced."))
        if add:
            body = str(add.get("body") or "").strip()[:MAX_TEXT]
            if not body:
                raise UserError(request.env._("Write what should change."))
            try:
                position = {"page": int(add["page"]), "x": float(add["x"]), "y": float(add["y"])}
            except (KeyError, TypeError, ValueError) as error:
                raise ValidationError(request.env._("The correction is outside the page.")) from error
            galley.env["jurnal.mark"].create({"galley_id": galley.id, "body": body, "partner_id": self._get_writer(galley).id, **position})
        if remove:
            # Hanya koreksi di bukti cetak ini yang bisa dihapus, id lain diabaikan
            galley.mark_ids.filtered(lambda m: m.id == remove).unlink()
        return self._marks(galley)

    @http.route("/my/proofs/<int:galley_id>/answer", type="http", auth="public", methods=["POST"], website=True)
    def portal_answer(self, galley_id, access_token=None, decision=None, note=None, **post):
        try:
            galley = self._get_galley(galley_id, access_token)
        except (AccessError, MissingError):
            return request.redirect("/my")
        try:
            galley._answer(self._get_writer(galley), decision == "approve", (note or "").strip()[:MAX_TEXT])
        except UserError as error:
            request.session["jurnal_proof_error"] = str(error)
        return request.redirect(f"/my/proofs/{galley.id}?access_token={access_token or ''}")
