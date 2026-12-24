import base64
import io

from reportlab.lib.units import mm
from reportlab.pdfgen.canvas import Canvas

from odoo.tools.pdf import PdfWriter

from odoo.addons.jurnal_base.tests.common import JournalCommon


def make_pdf(pages=4, width=210, height=297, title="Judul", text=None):
    """PDF kecil. Tanpa teks isinya halaman kosong, dengan teks memakai Helvetica yang tidak tertanam."""
    buffer = io.BytesIO()
    if not text:
        writer = PdfWriter()
        for _number in range(pages):
            writer.add_blank_page(width * mm, height * mm)
        if title:
            writer.add_metadata({"/Title": title})
        writer.write(buffer)
        return buffer.getvalue()
    canvas = Canvas(buffer, pagesize=(width * mm, height * mm))
    if title:
        canvas.setTitle(title)
    for _number in range(pages):
        canvas.drawString(50, 50, text)
        canvas.showPage()
    canvas.save()
    return buffer.getvalue()


class ProductionCommon(JournalCommon):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.proofreader = cls._new_user("t_proof")
        cls.env["jurnal.member"].search([("company_id", "=", cls.company.id)]).active = False
        cls.member, cls.member_other, cls.member_proof = cls.env["jurnal.member"].create(
            [
                {"user_id": cls.staff.id, "does_copyedit": True, "does_layout": True, "pages_per_day": 4},
                {"user_id": cls.other.id, "does_layout": True, "pages_per_day": 2},
                {"user_id": cls.proofreader.id, "does_proof": True, "pages_per_day": 5},
            ]
        )

    @classmethod
    def _to_layout(cls, article=None, **vals):
        article = article or cls._new_article(**vals)
        article.stage = "copyedit"
        article.stage = "layout"
        return article

    @classmethod
    def _upload(cls, article, user=None, content=None, **vals):
        user = user or article.assigned_id
        return (
            cls.env["jurnal.galley"]
            .with_user(user)
            .with_context(mail_notify_force_send=False)
            .create({"article_id": article.id, "pdf": base64.b64encode(content or make_pdf()), "pdf_name": "bukti.pdf", **vals})
        )

    @classmethod
    def _to_proof(cls, article=None):
        article = article or cls._to_layout()
        galley = cls._upload(article)
        galley.action_check_all()
        galley.action_send()
        return galley
