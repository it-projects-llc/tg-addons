from odoo import fields, models


class ProductTemplate(models.Model):
    _inherit = "product.template"

    is_partner_barcode_required = fields.Boolean(
        help="If enabled, payment is denied for contact without barcode in eCommerce",
    )
