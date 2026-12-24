{
    "name": "Journal OJS Sync",
    "version": "19.0.1.0.0",
    "category": "Services/Publishing",
    "summary": "Read accepted articles from Open Journal Systems, without changing anything there",
    "author": "Muhamad Ivan Fadilah",
    "website": "https://github.com/muhamadivan1/odoo-penerbitan-jurnal",
    "license": "LGPL-3",
    "depends": ["jurnal_base"],
    "data": [
        "data/ir_cron_data.xml",
        "views/jurnal_views.xml",
    ],
}
