from odoo.exceptions import UserError
from odoo.tests import Form, tagged

from .common import JournalCommon


@tagged("post_install", "-at_install")
class TestIssue(JournalCommon):
    def _pages(self, *articles):
        return [(a.first_page, a.last_page) for a in articles]

    def test_page_numbers_flow(self):
        a, b, c = (self._new_article(name, pages, position=index) for index, (name, pages) in enumerate([("A", 5), ("B", 8), ("C", 3)]))
        self.assertEqual(self._pages(a, b, c), [(1, 5), (6, 13), (14, 16)])
        self.assertEqual(self.issue.page_total, 16)
        a.page_count = 7
        self.assertEqual(self._pages(a, b, c), [(1, 7), (8, 15), (16, 18)])
        self.issue.start_page = 101
        self.assertEqual(self._pages(a, b, c)[0], (101, 107))
        self.assertEqual(self.issue.page_total, 18)

    def test_withdrawn_article_leaves_no_gap(self):
        a, b = self._new_article("A", 5, position=1), self._new_article("B", 8, position=2)
        a.action_withdraw()
        self.assertEqual(self._pages(a, b), [(0, 0), (1, 8)])
        self.assertEqual(self.issue.article_count, 1)

    def test_start_on_the_right(self):
        self.journal.start_on_right = True
        a, b = self._new_article("A", 5, position=1), self._new_article("B", 4, position=2)
        c = self._new_article("C", 2, position=3)
        self.assertEqual(self._pages(a, b, c), [(1, 5), (7, 10), (11, 12)])
        self.assertEqual(self.issue.page_total, 12)

    def test_reorder(self):
        a, b, c = (self._new_article(name, 4, position=10) for name in "ABC")
        self.issue.with_user(self.editor).reorder_articles([c.id, a.id, b.id])
        self.assertEqual(self._pages(c, a, b), [(1, 4), (5, 8), (9, 12)])
        with self.assertRaisesRegex(UserError, "Somebody else changed"):
            self.issue.with_user(self.editor).reorder_articles([c.id, a.id])
        with self.assertRaisesRegex(UserError, "content of an issue"):
            self.issue.with_user(self.staff).reorder_articles([a.id, b.id, c.id])

    def test_new_issue_continues_the_volume(self):
        self._new_article(pages=20)
        form = Form(self.env["jurnal.issue"])
        form.journal_id = self.journal
        self.assertEqual((form.volume, form.number, form.start_page), (3, 2, 21))

    def test_publish_needs_ready_articles(self):
        self.issue.action_start()
        with self.assertRaisesRegex(UserError, "has no articles"):
            self.issue.action_publish()
        self._new_article("Belum siap")
        with self.assertRaisesRegex(UserError, "Belum siap"):
            self.issue.action_publish()

    def test_status_cannot_be_written_around_the_rules(self):
        """Impor atau RPC yang menulis status langsung tetap diperiksa."""
        self._new_article()
        with self.assertRaisesRegex(UserError, "not ready yet"):
            self.issue.write({"state": "published"})

    def test_issue_with_articles_cannot_be_deleted(self):
        self._new_article()
        with self.assertRaisesRegex(UserError, "Move the articles"):
            self.issue.unlink()
