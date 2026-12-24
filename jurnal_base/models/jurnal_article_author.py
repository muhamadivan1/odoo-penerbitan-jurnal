from odoo import fields, models


class JurnalArticleAuthor(models.Model):
    _name = "jurnal.article.author"
    _description = "Article Author"
    _order = "sequence, id"
    _rec_name = "partner_id"

    article_id = fields.Many2one("jurnal.article", required=True, ondelete="cascade", index=True)
    sequence = fields.Integer(default=10)
    partner_id = fields.Many2one("res.partner", string="Author", required=True, ondelete="restrict", index=True)
    email = fields.Char(related="partner_id.email", readonly=False)
    affiliation = fields.Char()
    orcid = fields.Char(string="ORCID")
    is_corresponding = fields.Boolean(string="Corresponding")

    _author_unique = models.Constraint("unique (article_id, partner_id)", "This author is already listed.")
