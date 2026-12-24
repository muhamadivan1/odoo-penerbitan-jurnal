from odoo.fields import Command
from odoo.tests import HttpCase, tagged

from odoo.addons.jurnal_produksi.tests.common import ProductionCommon


@tagged("post_install", "-at_install")
class TestHome(ProductionCommon, HttpCase):
    def _data(self, user, **kwargs):
        return self.env["jurnal.home"].with_user(user).with_company(self.company).get_data(**kwargs)

    def _alerts(self, user):
        return {alert["key"]: alert["count"] for alert in self._data(user)["alerts"]}

    def test_chosen_issue(self):
        later = self.env["jurnal.issue"].create({"journal_id": self.journal.id, "volume": 3, "number": 2, "planned_date": "2031-01-01"})
        self._new_article(pages=5)
        data = self._data(self.editor, issue_id=self.issue.id)["issue"]
        self.assertEqual((data["pages"], data["count"], data["ready"]), (5, 1, 0))
        self.assertEqual(self._data(self.editor, issue_id=later.id)["issue"]["id"], later.id)

    def test_desk_shows_own_jobs(self):
        article = self._to_layout()
        self.assertIn(article.id, [job["article_id"] for job in self._data(self.staff)["jobs"]])
        self.assertFalse(self._data(self.other)["jobs"])

    def test_alerts_depend_on_the_role(self):
        before = self._alerts(self.editor).get("no_issue", 0)
        self._new_article(issue_id=False)
        self.assertEqual(self._alerts(self.editor)["no_issue"], before + 1)
        self.assertNotIn("no_issue", self._alerts(self.staff))

    def test_corrections_alert_goes_to_the_layout_editor(self):
        article = self._to_layout()
        self._to_proof(article)._answer(self.author, False, "Perbaiki")
        self.assertEqual(self._alerts(self.staff)["corrections"], 1)
        self.assertNotIn("corrections", self._alerts(self.other))

    def test_weekly_pages(self):
        before = sum(self._data(self.editor)["weekly"]["series"]["copyedit"])
        self._to_layout(pages=9)
        weekly = self._data(self.editor)["weekly"]
        self.assertEqual(sum(weekly["series"]["copyedit"]) - before, 9)
        self.assertGreaterEqual(weekly["series"]["copyedit"][-1], 9)

    def test_team_load_is_for_the_editor(self):
        self._to_layout(pages=8)
        self.env.invalidate_all()  # setiap permintaan sungguhan selalu mulai dengan cache kosong
        rows = {row["name"]: row["days"] for row in self._data(self.editor)["team"]}
        self.assertEqual(rows[self.staff.name], 2)
        self.assertEqual(self._data(self.staff)["team"], [])

    def test_home_screen(self):
        """Pengguna menekan Mulai di beranda, lalu membuka layar lain dari ikonnya."""
        self.staff.group_ids = [Command.link(self.env.ref("jurnal_base.group_jurnal_user").id)]
        job = self._to_layout().open_job_id
        self.browser_js(
            "/odoo/journal-home",
            """
            const wait = (check) => new Promise((resolve) => {
                const timer = setInterval(() => {
                    const found = check();
                    if (found) { clearInterval(timer); resolve(found); }
                }, 100);
            });
            (async () => {
                (await wait(() => document.querySelector(".o_desk .btn-primary"))).click();
                await wait(() => document.querySelector(".o_desk li") && !document.querySelector(".o_desk .btn-primary"));
                document.querySelectorAll(".o_launch")[1].click();
                await wait(() => document.querySelector(".o_jurnal_board"));
                console.log("test successful");
            })();
            """,
            login="t_staff",
            timeout=60,
        )
        self.assertEqual(job.state, "doing")
