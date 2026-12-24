{
    "name": "Journal Finance",
    "version": "19.0.1.0.0",
    "category": "Accounting",
    "summary": "Publication fees (APC) for authors and fees for the production team",
    "author": "Muhamad Ivan Fadilah",
    "website": "https://github.com/muhamadivan1/odoo-penerbitan-jurnal",
    "license": "LGPL-3",
    "depends": ["jurnal_produksi", "account"],
    "data": [
        "security/jurnal_rules.xml",
        "security/ir.model.access.csv",
        "views/jurnal_fee_views.xml",
        "views/jurnal_views.xml",
    ],
}
