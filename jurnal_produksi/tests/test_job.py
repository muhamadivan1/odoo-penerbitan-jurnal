from datetime import date, timedelta

from freezegun import freeze_time

from odoo.exceptions import UserError
from odoo.tests import tagged

from .common import ProductionCommon


@tagged("post_install", "-at_install")
@freeze_time("2030-05-06 03:00:00")  # Senin
class TestJob(ProductionCommon):
    def test_job_follows_the_stage(self):
        article = self._new_article(pages=8)
        article.with_user(self.editor).action_next_stage()
        job = article.open_job_id
        self.assertRecordValues(
            job, [{"kind": "copyedit", "user_id": self.staff.id, "pages": 8, "round": 1, "date_start": date(2030, 5, 6), "date_deadline": date(2030, 5, 7)}]
        )
        article.with_user(self.staff).action_next_stage()
        self.assertEqual((job.state, job.done_on), ("done", date(2030, 5, 6)))
        self.assertEqual(article.open_job_id.kind, "layout")

    def test_shortest_queue_counts_days_not_articles(self):
        """12 halaman di tangan yang cepat (3 hari) tetap lebih pendek daripada 8 halaman di tangan yang lambat (4 hari)."""
        self.assertEqual(self._to_layout(pages=12).assigned_id, self.staff)
        self.assertEqual(self._to_layout(pages=8).assigned_id, self.other)
        self.assertEqual(self._to_layout(pages=2).assigned_id, self.staff)

    def test_new_job_waits_for_the_previous_one(self):
        self.member_other.active = False
        self._to_layout(pages=12)  # Senin sampai Rabu
        second = self._to_layout(pages=12).open_job_id
        # Kamis, Jumat, lalu Senin karena akhir pekan dilewati
        self.assertEqual((second.date_start, second.date_deadline), (date(2030, 5, 9), date(2030, 5, 13)))
        urgent = self._to_layout(pages=4, priority="1").open_job_id
        self.assertEqual(urgent.date_start, date(2030, 5, 6))

    def test_company_holidays_are_skipped(self):
        self.env["resource.calendar.leaves"].create(
            {"name": "Libur", "date_from": "2030-05-07 00:00:00", "date_to": "2030-05-07 16:00:00", "calendar_id": self.company.resource_calendar_id.id}
        )
        start, end = self.env["jurnal.member"]._plan(self.company, date(2030, 5, 6), 2)
        self.assertEqual((start, end), (date(2030, 5, 6), date(2030, 5, 8)))

    def test_article_of_a_colleague(self):
        article = self._to_layout()
        self.assertEqual(article.assigned_id, self.staff)
        with self.assertRaisesRegex(UserError, "assigned to"):
            article.with_user(self.other).stage = "copyedit"

    def test_planning_belongs_to_the_editor(self):
        job = self._to_layout().open_job_id
        for vals in ({"date_deadline": "2030-06-01"}, {"user_id": self.other.id}, {"state": "done"}):
            with self.subTest(vals=vals), self.assertRaises(UserError):
                job.with_user(self.staff).write(vals)
        with self.assertRaisesRegex(UserError, "Only the managing editor"):
            job.with_user(self.other).action_start()
        job.with_user(self.staff).action_start()
        self.assertEqual(job.state, "doing")

    def test_reschedule(self):
        job = self._to_layout().open_job_id
        job.with_user(self.editor).reschedule(self.other.id, "2030-05-08", "2030-05-10")
        self.assertRecordValues(job, [{"user_id": self.other.id, "date_start": date(2030, 5, 8), "date_deadline": date(2030, 5, 10)}])
        self.assertEqual(job.article_id.assigned_id, self.other)
        with self.assertRaisesRegex(UserError, "does not do layout"):
            job.with_user(self.editor).reschedule(self.proofreader.id, "2030-05-08", "2030-05-10")

    def test_finished_job_cannot_move(self):
        article = self._to_layout()
        done = article.job_ids.filtered(lambda j: j.kind == "copyedit")
        with self.assertRaisesRegex(UserError, "already finished"):
            done.with_user(self.editor).reschedule(self.staff.id, "2030-05-08", "2030-05-10")

    def test_late(self):
        job = self._to_layout().open_job_id
        self.assertFalse(job.is_late)
        with freeze_time("2030-05-20"):
            job.invalidate_recordset(["is_late"])
            self.assertTrue(job.is_late)
            self.assertIn(job, self.env["jurnal.job"].search([("is_late", "=", True)]))
            self.assertNotIn(job, self.env["jurnal.job"].search([("is_late", "=", False)]))

    def test_withdrawn_article_cancels_the_job(self):
        article = self._to_layout()
        job = article.open_job_id
        article.action_withdraw()
        self.assertEqual(job.state, "cancelled")
        self.assertFalse(article.open_job_id)

    def test_nobody_available(self):
        self.member_proof.active = False
        self.env["jurnal.member"].search([("does_layout", "=", True)]).active = False
        job = self._to_layout().open_job_id
        self.assertFalse(job.user_id)
        self.assertEqual(job.date_deadline, date(2030, 5, 8))

    def test_forecast(self):
        self._new_article(pages=12)
        # Penyuntingan 3 hari, layout 12/3 = 4 hari, penulis 3 hari, dimulai besok
        expected = self.env["jurnal.member"]._plan(self.company, date(2030, 5, 7), 10)[1]
        self.assertEqual(self.issue.forecast_date, expected)
        self.assertFalse(self.issue.is_at_risk)
        self.issue.planned_date = expected - timedelta(days=1)
        self.assertTrue(self.issue.is_at_risk)

    def test_timeline_data(self):
        job = self._to_layout().open_job_id
        data = self.env["jurnal.job"].with_user(self.staff).get_timeline_data("2030-05-06", 14)
        self.assertEqual([day["off"] for day in data["days"][:7]], [False] * 5 + [True] * 2)
        self.assertFalse(data["can_plan"])
        self.assertIn(job.id, [row["id"] for row in data["jobs"]])
        self.assertEqual(len(self.env["jurnal.job"].get_timeline_data("2030-05-06", 9999)["days"]), 62)
