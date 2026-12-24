from odoo.exceptions import UserError
from odoo.tests import tagged

from ..models.jurnal_journal import valid_issn
from .common import JournalCommon


@tagged("post_install", "-at_install")
class TestJournal(JournalCommon):
    def test_issn_check_digit(self):
        # 0317-8471 dan 1050-124X adalah contoh di pedoman ISSN
        for issn, expected in {"0317-8471": True, "1050-124X": True, "0317-8472": False, "03178471": False, "0317-847x": False, "": False}.items():
            with self.subTest(issn=issn):
                self.assertEqual(valid_issn(issn), expected)
        with self.assertRaisesRegex(UserError, "not a valid ISSN"):
            self.journal.issn_online = "0317-8472"

    def test_doi_prefix(self):
        with self.assertRaisesRegex(UserError, "DOI prefix"):
            self.journal.doi_prefix = "10.5555/"

    def test_next_issue(self):
        earlier = self.env["jurnal.issue"].create({"journal_id": self.journal.id, "volume": 2, "number": 9, "planned_date": "2030-01-01"})
        self.assertEqual(self.journal.next_issue_id, earlier)

    def test_active_articles(self):
        self._new_article()
        self._new_article().action_withdraw()
        self.assertEqual(self.journal.active_article_count, 1)
