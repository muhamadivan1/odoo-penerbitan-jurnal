{
    "name": "Journal Publishing",
    "version": "19.0.1.0.0",
    "category": "Services/Publishing",
    "summary": "Journals, issues, articles and authors, from acceptance to publication",
    "author": "Muhamad Ivan Fadilah",
    "website": "https://github.com/muhamadivan1/odoo-penerbitan-jurnal",
    "license": "LGPL-3",
    "depends": ["mail"],
    "data": [
        "security/jurnal_groups.xml",
        "security/jurnal_rules.xml",
        "security/ir.model.access.csv",
        "data/ir_sequence_data.xml",
        "views/jurnal_article_views.xml",
        "views/jurnal_issue_views.xml",
        "views/jurnal_journal_views.xml",
        "views/jurnal_menus.xml",
    ],
    "assets": {
        "web.assets_backend": ["jurnal_base/static/src/**/*"],
    },
    "application": True,
}
