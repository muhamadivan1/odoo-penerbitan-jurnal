from odoo.tests import TransactionCase

from odoo.addons.mail.tests.common import mail_new_test_user


class JournalCommon(TransactionCase):
    """Satu jurnal, satu edisi, satu redaktur, dan dua staf. Dipakai semua modul."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # su=True hanya untuk menyiapkan data. Hak akses diuji lewat with_user(...) di tiap tes
        cls.env = cls.env(su=True, context={**cls.env.context, "tracking_disable": True, "no_reset_password": True})
        cls.company = cls.env.company
        cls.editor = cls._new_user("t_editor", "jurnal_base.group_jurnal_manager")
        cls.staff = cls._new_user("t_staff")
        cls.other = cls._new_user("t_other")
        cls.journal = cls.env["jurnal.journal"].create(
            {"name": "Jurnal Tes", "code": "TES", "doi_prefix": "10.5555", "company_id": cls.company.id, "editor_id": cls.editor.id}
        )
        cls.issue = cls.env["jurnal.issue"].create({"journal_id": cls.journal.id, "volume": 3, "number": 1, "planned_date": "2030-06-14"})
        cls.author = cls.env["res.partner"].create({"name": "Rina Kusuma Wardani", "email": "rina@example.com"})

    @classmethod
    def _new_user(cls, login, groups="jurnal_base.group_jurnal_user"):
        return mail_new_test_user(cls.env, login=login, groups=groups, company_id=cls.company.id)

    @classmethod
    def _new_article(cls, name="Naskah", pages=8, **vals):
        return cls.env["jurnal.article"].create(
            {
                "name": name,
                "journal_id": cls.journal.id,
                "issue_id": cls.issue.id,
                "page_count": pages,
                "author_ids": [(0, 0, {"partner_id": cls.author.id, "is_corresponding": True})],
                **vals,
            }
        )
