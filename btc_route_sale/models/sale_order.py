

from odoo import models, fields, api, _


class SaleOrder(models.Model):
    _inherit = "sale.order"

    is_referred = fields.Boolean(related="partner_id.is_referred")
    referred_id = fields.Many2one("res.partner", string="Referred by", domain="[('active', '=', True)]")

    def _prepare_invoice(self, **kwargs):
        invoice_vals = super(SaleOrder, self)._prepare_invoice(**kwargs)
        invoice_vals['referred_id'] = self.referred_id.id
        return invoice_vals

    @api.onchange('partner_id')
    def onchange_partner_id(self):
        super(SaleOrder, self).onchange_partner_id()
        self.referred_id = self.partner_id.referred_id
