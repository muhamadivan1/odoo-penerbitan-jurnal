{
    "name": "Journal Author Portal",
    "version": "19.0.1.0.0",
    "category": "Services/Publishing",
    "summary": "Authors mark corrections right on the page and approve their proof",
    "author": "Muhamad Ivan Fadilah",
    "website": "https://github.com/muhamadivan1/odoo-penerbitan-jurnal",
    "license": "LGPL-3",
    "depends": ["jurnal_produksi"],
    "data": ["views/portal_templates.xml"],
    "assets": {
        "web.assets_frontend": [
            "jurnal_produksi/static/src/pdf_pages.js",
            "jurnal_produksi/static/src/proof/proof.scss",
            "jurnal_portal_penulis/static/src/**/*",
        ],
    },
    "auto_install": True,
}
