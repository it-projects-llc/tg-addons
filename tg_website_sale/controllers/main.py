from odoo import _
from odoo.http import request

from odoo.addons.website_sale.controllers.main import WebsiteSale


class TGWebsiteSale(WebsiteSale):
    def _get_mandatory_fields_billing(self, *args, **kw):
        req = super()._get_mandatory_fields_billing(*args, **kw)
        if not request.env.user._is_public() and "email" in req:
            req.remove("email")
        return req

    def _get_shop_payment_values(self, order, **kwargs):
        values = super()._get_shop_payment_values(order, **kwargs)
        warnings = []

        if not order.partner_id.barcode and any(
            order.mapped("order_line.product_id.is_partner_barcode_required")
        ):
            warnings.append(
                (
                    _("There is no barcode linked to your profile"),
                    _(
                        "If you are already on-site and have a wristband, please contact Hub service for assistance otherwise you can proceed and complete the order."  # noqa: E501
                    ),
                )
            )

        values["warnings"] = warnings
        return values
