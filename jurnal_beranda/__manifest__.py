{
    "name": "Journal Home",
    "version": "19.0.1.0.0",
    "category": "Services/Publishing",
    "summary": "Start page: the next issue, your work, what needs attention, and every screen one click away",
    "author": "Muhamad Ivan Fadilah",
    "website": "https://github.com/muhamadivan1/odoo-penerbitan-jurnal",
    "license": "LGPL-3",
    "depends": ["jurnal_keuangan", "jurnal_ojs", "jurnal_portal_penulis"],
    "data": ["views/jurnal_home_views.xml"],
    "demo": ["demo/jurnal_demo.xml"],
    "assets": {
        "web.assets_backend": ["jurnal_beranda/static/src/**/*"],
    },
    "application": True,
}
