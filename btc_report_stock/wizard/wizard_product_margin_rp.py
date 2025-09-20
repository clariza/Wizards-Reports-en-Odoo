import base64

from dateutil.relativedelta import relativedelta
from odoo import api, models, fields, _
from odoo.exceptions import Warning
from datetime import date, datetime, timedelta


class WizardProductMarginRp(models.TransientModel):
    _name = "wizard.product.margin.rp"
    _description = "Get Sale Margin Report"

    start_date = fields.Date(string="Start Date")
    end_date = fields.Date(string="End Date")
    company_id = fields.Many2one('res.company', default=lambda x: x.env.company)
    partner_id = fields.Many2one('res.partner', default=lambda x: x.env.company.partner_id)
    show_tax = fields.Boolean('Show Taxes', default=False)
    show_receipt = fields.Boolean(default=True)

    @api.onchange('start_date')
    def _onchange_start_date(self):
        if self.start_date and not self.end_date:
            self.end_date = self.last_day_of_month(date(int(self.start_date.year), int(self.start_date.month), 1))
            print(str(self.end_date))

    def get_report(self):
        format = "%Y-%m-%d"
        if datetime.strptime(str(self.end_date), format) < datetime.strptime(str(self.start_date), format):
            raise Warning("End date should be lower than start date")

        data = {}
        data["start_date"] = str(self.start_date)
        data["end_date"] = str(self.end_date)
        # data["company_id"] = str(self.company_id.id)
        data["partner_id"] = str(self.partner_id.id)
        data['report_def_obj'] = self.name
        data['print_header'] = self.print_header
        data['separator'] = self.separator
        data['paired_columns'] = self.paired_columns
        self.env['report.result'].generate_report(data)

    def last_day_of_month(self, any_day):
        next_month = any_day.replace(day=28) + timedelta(days=4)
        return next_month - timedelta(days=next_month.day)

    def generate_report(self):
        self.ensure_one()
        domain = [('state', '=', 'posted')]
        domain += [('move_type', 'in', ('out_invoice', 'out_receipt'))]
        domain += [('state_factura', '=', 'V')]
        domain += [('invoice_date', '>=', self.start_date), ('invoice_date', '<=', self.end_date), ('state', '=', 'posted')]
        obj_invoices = self.env['account.move'].search(domain)
        obj_rp_products = []
        for rec in obj_invoices:
            is_invoice = False
            if rec.move_type in ['out_invoice']:
                is_invoice = True
            order_id = self.env['sale.order'].search([('name', '=', rec.invoice_origin)], limit=1)
            for line in order_id.order_line:
                #if line.product_uom_qty > 0:
                if line.qty_invoiced > 0:
                    pr_id = self.env['rp.product.product.line'].create({
                        'move_id': rec.id,
                        'is_invoice': is_invoice,
                        'partner_id': rec.partner_id.id,
                        'product_id': line.product_id.id,
                        'price_unit': line.price_unit,
                        #'qty': line.product_uom_qty,
                        'qty': line.qty_invoiced,
                        'cost': line.purchase_price,
                        'total': line.price_total,
                        'utility': line.margin,
                    })
                    obj_rp_products.append(pr_id.id)
        rp_payment_sale_id = self.env['rp.product.product.report'].create({
            'product_ids': [(6, False, obj_rp_products)],
            'company_id': self.company_id.id,
            'show_tax': self.show_tax,
            'show_receipt': self.show_receipt,
            'start_date': self.start_date,
            'end_date': self.end_date
        })
        if self._context.get('excel_report'):
            data_value = {
                'start_date': self.start_date,
                'end_date': self.end_date,
                'show_tax': self.show_tax,
                'show_receipt': self.show_receipt,
                'domain': domain,
                'company_id': self.company_id.id
            }
            report_name = 'report_xlsx.rp_product_margin_xlsx'
            return (
                self.env["ir.actions.report"]
                    .search(
                    [("report_name", "=", report_name), ("report_type", "=", 'xlsx')],
                    limit=1,
                ).report_action(self, data=data_value)
            )
        else:
            return self.env.ref('btc_report_stock.product_margin_report_btc').report_action(rp_payment_sale_id)


class RpSaleProductReport(models.TransientModel):
    _name = "rp.product.product.report"
    _description = 'Product Product Report'

    product_ids = fields.Many2many('rp.product.product.line', 'rp_product_product_line_id')
    company_id = fields.Many2one('res.company')
    start_date = fields.Date(string="Start Date")
    end_date = fields.Date(string="End Date")
    show_tax = fields.Boolean('Show Taxes', default=False)
    show_receipt = fields.Boolean(default=True)


class RpProductProductLine(models.TransientModel):
    _name = "rp.product.product.line"
    _description = 'Product Product'
    _order = 'date asc'

    date = fields.Date()
    move_id = fields.Many2one('account.move')
    is_invoice = fields.Boolean()
    partner_id = fields.Many2one('res.partner')
    product_id = fields.Many2one('product.product')
    qty = fields.Float()
    price_unit = fields.Float()
    cost = fields.Float()
    total = fields.Float()
    utility = fields.Float()
    iva = fields.Float()
    it = fields.Float()
    company_id = fields.Many2one('res.company')
