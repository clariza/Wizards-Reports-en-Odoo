import base64

from dateutil.relativedelta import relativedelta
from odoo import api, models, fields, _
from odoo.exceptions import Warning
from datetime import date, datetime, timedelta


class WizardStockValuationRp(models.TransientModel):
    _name = "wizard.stock.valuation.rp"
    _description = "Get Stock Valuation Report"

    start_date = fields.Date(string="Start Date")
    end_date = fields.Date(string="End Date")
    to_date = fields.Datetime(string="Inventory to Date")
    company_id = fields.Many2one('res.company', default=lambda x: x.env.company)
    partner_id = fields.Many2one('res.partner', default=lambda x: x.env.company.partner_id)

    product_brand_id = fields.Many2one("product.brand", string="Brand")
    product_ids = fields.Many2many('product.product')
    show_forecast = fields.Boolean(default=False)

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

        if self.to_date:
            ctx = dict(
                active_model='stock.quant',
                allowed_company_ids=[self.company_id.id],
                lang="es_BO",
                to_date=self.to_date,
                tz="America/La_Paz",
            )

        #domain = [('company_id', '=', self.company_id.id)]
        domain = [('active', '=', True)]
        domain += [('type', '=', 'product')]
        if self.product_brand_id:
            domain += [('product_brand_id.id', '=', self.product_brand_id.id)]
        if self.product_ids:
            domain += [('id', 'in', self.product_ids.ids)]
        if self.show_forecast:
            domain += [('virtual_available', '<', 0)]
        else:
            domain += [('qty_available', '>=', 1)]
        obj_products = self.env['product.product'].with_context(ctx).search(domain)
            #.ids
            #.sorted(key=lambda r: r.partner_id).ids
        obj_rp_products = []
        for rec in obj_products:
            pr_id = self.env['rp.product.product'].create({
                'default_code': rec.default_code,
                'name': rec.name,
                'product_brand_id': rec.product_brand_id.id,
                'virtual_available': rec.virtual_available,
                'qty_available': rec.qty_available,
                'standard_price': rec.standard_price,
            })
            obj_rp_products.append(pr_id.id)
        rp_payment_sale_id = self.env['rp.stock.product.report'].create({
            #'product_ids': [(6, False, obj_products)],
            'product_ids': [(6, False, obj_rp_products)],
            'company_id': self.company_id.id,
            'product_brand_id': self.product_brand_id.id if self.product_brand_id else None,
            'show_forecast': self.show_forecast,
            'start_date': self.start_date,
            'end_date': self.end_date,
            'to_date': self.to_date
        })
        if self._context.get('excel_report'):
            data_value = {
                'start_date': self.start_date,
                'end_date': self.end_date,
                'day': self.day,
                'partner_id': self.partner_id.id,
                'user_id': self.user_id.id,
                'branch_id': self.branch_id.id,
                'sale_zone_id': self.sale_zone_id.id,
                'domain': domain,
                'company_id': self.company_id.id
            }
            report_name = 'report_xlsx.rp_invoice_open_xlsx'
            return (
                self.env["ir.actions.report"]
                    .search(
                    [("report_name", "=", report_name), ("report_type", "=", 'xlsx')],
                    limit=1,
                ).report_action(self, data=data_value)
            )
        else:
            return self.env.ref('btc_report_stock.stock_product_report_btc').report_action(rp_payment_sale_id)

    def generate_report_xlsx(self):
        context = self._context
        datas = {'ids': context.get('active_ids', [])}
        datas['model'] = 'wizard.stock.valuation.rp'
        datas['form'] = self.read()[0]
        for field in datas['form'].keys():
            if isinstance(datas['form'][field], tuple):
                datas['form'][field] = datas['form'][field][0]
        if context.get('excel_report'):
            return self.env.ref('btc_report_stock.report_valuation_xlsx').report_action(self, data=datas)

class RpStockProductReport(models.TransientModel):
    _name = "rp.stock.product.report"
    _description = 'Stock Product Report'
    _order = 'name desc,date desc'

    #product_ids = fields.Many2many('product.product', 'product_id')
    product_ids = fields.Many2many('rp.product.product', 'rp_product_id')
    product_brand_id = fields.Many2one("product.brand", string="Brand")
    name = fields.Char()
    company_id = fields.Many2one('res.company')
    start_date = fields.Date(string="Start Date")
    end_date = fields.Date(string="End Date")
    to_date = fields.Datetime(string="Inventory to Date")
    show_forecast = fields.Boolean(default=False)


class RpProductProduct(models.TransientModel):
    _name = "rp.product.product"
    _description = 'Product Product'
    _order = 'name asc'

    default_code = fields.Char()
    name = fields.Char()
    product_brand_id = fields.Many2one("product.brand", string="Brand")
    virtual_available = fields.Float(digits=(10, 8))
    qty_available = fields.Float(digits=(10, 8))
    standard_price = fields.Float(digits=(10, 8))
    company_id = fields.Many2one('res.company')
