from lxml import etree

from odoo.tests import HttpCase, tagged

from .common import ProductionCommon, make_pdf


@tagged("post_install", "-at_install")
class TestScreens(ProductionCommon, HttpCase):
    """Dibuka di Chrome sungguhan. Error JavaScript apa pun membuat tes gagal."""

    def test_flatplan_data(self):
        article = self._to_layout(pages=4)
        self._upload(article)
        data = self.issue.with_user(self.staff).get_flatplan_data()
        self.assertFalse(data["can_edit"])
        self.assertEqual([(a["first"], a["last"], a["galley_id"]) for a in data["articles"]], [(1, 4, article.current_galley_id.id)])
        self.assertTrue(self.issue.with_user(self.editor).get_flatplan_data()["can_edit"])

    def test_flatplan_screen(self):
        """Gambar halaman tampil, lalu tombol turun mengubah urutan dan nomor halaman."""
        first = self._to_layout(name="Pertama", pages=4, position=1)
        self._upload(first, content=make_pdf(3))
        second = self._new_article("Kedua", 6, position=2)
        self.browser_js(
            f"/odoo/journal-flatplan/{self.issue.id}",
            """
            const wait = (check) => new Promise((resolve) => {
                const timer = setInterval(() => {
                    const found = check();
                    if (found) { clearInterval(timer); resolve(found); }
                }, 100);
            });
            (async () => {
                await wait(() => document.querySelectorAll(".o_paper canvas.o_drawn").length === 3);
                document.querySelector(".o_index_title").click();
                (await wait(() => document.querySelectorAll(".o_index_tools button")[1])).click();
                await wait(() => document.querySelector(".o_index_name").textContent === "Kedua");
                await wait(() => document.querySelector(".o_index_pages").textContent === "1–6");
                console.log("test successful");
            })();
            """,
            login="t_editor",
            timeout=60,
        )
        self.assertEqual((second.first_page, first.first_page), (1, 7))

    def test_timeline_screen(self):
        """Panah kanan menggeser pekerjaan satu hari, dan server menyimpannya."""
        job = self._to_layout().open_job_id
        deadline = job.date_deadline
        self.browser_js(
            "/odoo/journal-timeline",
            """
            const timer = setInterval(() => {
                const bar = document.querySelector(".o_job.o_job_todo");
                if (bar) {
                    clearInterval(timer);
                    bar.dispatchEvent(new KeyboardEvent("keydown", { key: "ArrowRight", bubbles: true }));
                    const done = setInterval(() => {
                        if (document.querySelector(".o_notification")) { clearInterval(done); console.log("test successful"); }
                    }, 100);
                }
            }, 100);
            """,
            login="t_editor",
            timeout=60,
        )
        self.assertEqual((job.date_deadline - deadline).days, 1)

    def test_cards_can_change_column(self):
        """Papan hanya bisa diseret antarkolom bila tahap di tampilannya tidak readonly."""
        arch = etree.fromstring(self.env["jurnal.article"].get_view(view_type="kanban")["arch"])
        stages = arch.xpath("//field[@name='stage']")
        self.assertTrue([node for node in stages if node.get("readonly") not in ("1", "True")])
