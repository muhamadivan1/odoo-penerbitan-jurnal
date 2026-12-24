from odoo.tests import TransactionCase, tagged

from ..tools import preflight
from .common import make_pdf

LOG = b"""This is pdfTeX
LaTeX Warning: Citation `belumada' on page 3 undefined on input line 57.
LaTeX Warning: Reference `fig:x' on page 4 undefined on input line 60.
Overfull \\hbox (12.5pt too wide) in paragraph at lines 10--12
Overfull \\hbox (1.2pt too wide) in paragraph at lines 20--21
Overfull \\vbox (30.0pt too high) has occurred while \\output is active
! Undefined control sequence.
"""


@tagged("post_install", "-at_install")
class TestPreflight(TransactionCase):
    def test_read_pdf(self):
        info = preflight.read_pdf(make_pdf(3, title="Judul Naskah"))
        self.assertEqual((info["pages"], info["title"], info["missing_fonts"]), (3, "Judul Naskah", []))
        self.assertFalse(preflight.wrong_size_pages(info["sizes"], 210, 297))
        self.assertEqual(preflight.wrong_size_pages(info["sizes"], 176, 250), [1, 2, 3])

    def test_missing_fonts(self):
        self.assertEqual(preflight.read_pdf(make_pdf(1, text="Halo"))["missing_fonts"], ["Helvetica"])

    def test_not_a_pdf(self):
        for content in (b"", b"bukan pdf", make_pdf()[:200]):
            with self.subTest(size=len(content)), self.assertRaises(ValueError):
                preflight.read_pdf(content)

    def test_latex_log(self):
        log = preflight.read_latex_log(LOG)
        self.assertEqual(log["citations"], ["belumada"])
        self.assertEqual(log["references"], ["fig:x"])
        self.assertEqual(log["errors"], ["Undefined control sequence."])
        self.assertEqual(log["overfull"], [(12.5, "10--12")])

    def test_wrapped_log_lines(self):
        """LaTeX memotong log di 79 karakter, tepat di tengah nama sitasi."""
        line = "LaTeX Warning: Citation `" + "x" * 70 + "' on page 1 undefined on input line 9."
        wrapped = (line[:79] + "\n" + line[79:] + "\n").encode()
        self.assertEqual(preflight.read_latex_log(wrapped)["citations"], ["x" * 70])
