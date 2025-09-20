from odoo import api, fields, models, _

class BTCResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    btc_check_report_cobrar = fields.Boolean(string="Check ocultar campos cuentas por cobrar")

    @api.model
    def get_values(self):
        res = super(BTCResConfigSettings, self).get_values()
        btc_check_report_cobrar = self.env['ir.config_parameter'].sudo().get_param('btc_route_sale.btc_check_report_cobrar')
        res.update(
            btc_check_report_cobrar=btc_check_report_cobrar
        )
        return res

    def set_values(self):
        res = super(BTCResConfigSettings, self).set_values()
        self.env['ir.config_parameter'].sudo().set_param('btc_route_sale.btc_check_report_cobrar', self.btc_check_report_cobrar)
        return res