from dateutil import parser
from datetime import datetime
from odoo import fields, models, api, _
from odoo import models
import logging
import json

_logger = logging.getLogger(__name__)


class RpProductMarginXlsx(models.AbstractModel):
    _name = "report.report_xlsx.rp_product_margin_xlsx"
    _inherit = "report.report_xlsx.abstract"
    _description = "Product Margin XLSX Report"

    def _get_report_name(self, report, data=False):
        company_id = data.get("company_id", False)
        report_name = _("Sale Margin Product")
        if company_id:
            company = self.env["res.company"].browse(company_id)
            suffix = " - {} - {}".format(company.name, company.currency_id.name)
            report_name = report_name + suffix
        return report_name

    def generate_xlsx_report(self, workbook, data, lines):
        cr = self.env.cr
        start_date = data['start_date']
        end_date = data['end_date']
        domain = data['domain']
        domain_line = data['domain']
        show_receipt = data['show_receipt']
        show_tax = data['show_tax']
        company_id = data['company_id']
        company = self.env["res.company"].browse(company_id)
        title = "Margen Ventas Neta de Productos" if not show_tax else "Margen Ventas Bruta de Productos"
        report_title = title

        sheet = workbook.add_worksheet(title)
        titulo1 = workbook.add_format({'font_size': 16, 'align': 'center', 'text_wrap': True, 'bold': True})
        titulo2 = workbook.add_format(
            {'font_size': 12, 'align': 'center', 'text_wrap': True, 'bottom': True, 'top': True, 'bold': True})
        titulo3 = workbook.add_format(
            {'font_size': 12, 'align': 'left', 'text_wrap': True, 'bottom': True, 'top': True, 'bold': True})
        titulo3_number = workbook.add_format(
            {'font_size': 12, 'align': 'right', 'text_wrap': True, 'bottom': True, 'top': True, 'bold': True,
             'num_format': '#,##0.00'})
        titulo4 = workbook.add_format(
            {'font_size': 12, 'align': 'center', 'text_wrap': True, 'bottom': True, 'top': True, 'left': True,
             'right': True, 'bold': True})

        number_left = workbook.add_format({'font_size': 10, 'align': 'left', 'num_format': '#,##0.00'})
        number_right_integer = workbook.add_format({'font_size': 10, 'align': 'right', 'num_format': '#0', 'right': True, 'left': True,
                                       'bottom': True, 'top': True})
        number_right = workbook.add_format({'font_size': 10, 'align': 'right', 'num_format': '#,##0.00', 'right': True, 'left': True,
                                       'bottom': True, 'top': True})
        number_right_bold = workbook.add_format(
            {'font_size': 10, 'align': 'right', 'num_format': '#,##0.00', 'bold': True, 'right': True, 'left': True,
                                       'bottom': True, 'top': True})
        number_right_col = workbook.add_format(
            {'font_size': 10, 'align': 'right', 'num_format': '#,##0.00', 'bg_color': 'silver'})
        number_center = workbook.add_format({'font_size': 10, 'align': 'center', 'num_format': '#,##0.00'})
        number_right_col.set_locked(False)

        letter1 = workbook.add_format({'font_size': 10, 'align': 'left', 'text_wrap': True})
        letter2 = workbook.add_format({'font_size': 10, 'align': 'left', 'bold': True})
        letter3 = workbook.add_format({'font_size': 10, 'align': 'right', 'text_wrap': True, 'right': True, 'left': True,
                                       'bottom': True, 'top': True})
        letter4 = workbook.add_format({'font_size': 10, 'align': 'left', 'text_wrap': True, 'bold': True})
        letter5 = workbook.add_format({'font_size': 10, 'align': 'left', 'bold': False, 'text_wrap': True, 'right': True, 'left': True,
                                       'bottom': True, 'top': True})
        letter_locked = letter3
        letter_locked.set_locked(False)

        sheet.set_column('A:A', 15, letter1)
        sheet.set_column('B:B', 15, letter1)
        sheet.set_column('C:C', 35, letter1)
        sheet.set_column('D:D', 30, letter1)
        sheet.set_column('E:E', 30, letter1)
        sheet.set_column('F:F', 15, letter1)
        sheet.set_column('G:G', 20, letter1)
        sheet.set_column('H:H', 15, letter1)
        sheet.set_column('I:I', 15, letter1)
        sheet.set_column('J:J', 15, letter1)
        sheet.set_column('K:K', 20, letter1)

        sheet.merge_range('A1:J1', report_title, titulo1)

        fecha_inicial = datetime.strptime(start_date, '%Y-%m-%d').strftime('%d/%m/%Y')
        fecha_final = datetime.strptime(end_date, '%Y-%m-%d').strftime('%d/%m/%Y')
        sheet.write(1, 0, 'Rango de Fechas: ', letter4)
        sheet.merge_range('B2:D2', fecha_inicial + ' - ' + fecha_final)
        sheet.write(2, 0, '{}: '.format(company.name).upper(), letter4)
        filter_location_name = 'Casa Matriz'
 
        sheet.merge_range('B3:D3', filter_location_name)

        sheet.write(4, 0, 'FECHA', titulo2)
        sheet.write(4, 1, 'CÓDIGO', titulo2)
        sheet.write(4, 2, 'PRODUCTO', titulo2)
        sheet.write(4, 3, 'COSTO', titulo2)
        sheet.write(4, 4, 'PRECIO', titulo2)
        sheet.write(4, 5, 'CANTIDAD', titulo2)
        sheet.write(4, 6, 'TOTAL', titulo2)
        index_utilidad = 7 if not show_tax else 9
        if show_tax:
            sheet.write(4, 7, 'IVA', titulo2)
            sheet.write(4, 8, 'IT', titulo2)
        sheet.write(4, index_utilidad, 'UTILIDAD', titulo2)
        sheet.freeze_panes(5, 0)

        filas = 4
        domain = [('state', '=', 'posted')]
        domain += [('move_type', 'in', ('out_invoice', 'out_receipt'))]
        domain += [('state_factura', '=', 'V')]
        domain += [('invoice_date', '>=', start_date), ('invoice_date', '<=', end_date), ('state', '=', 'posted')]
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
            'company_id': company.id,
            'show_tax': show_tax,
            'show_receipt': show_receipt,
            'start_date': start_date,
            'end_date': end_date
        })

        cost_total = 0
        qty_total = 0
        price_unit_total = 0
        total = 0
        total_margin = 0
        total_iva = 0
        total_it = 0

        for line in rp_payment_sale_id.product_ids:
            filas += 1
            inv = line.move_id
            iva = 0
            it = 0
            cost = 0
            sheet.write(filas, 0, inv.invoice_date.strftime('%d/%m/%Y'), letter5)
            sheet.write(filas, 1, line.product_id.default_code or '', letter5)
            sheet.write(filas, 2, line.product_id.name or '', letter5)
            cost = line.cost * line.qty
            cost_total = cost_total + cost
            sheet.write(filas, 3, cost or 0, number_right)
            price_unit_total = price_unit_total + line.price_unit
            sheet.write(filas, 4, line.price_unit or 0, number_right)
            qty_total = qty_total + line.qty
            sheet.write(filas, 5, line.qty or 0, number_right)
            total = total + line.total
            sheet.write(filas, 6, line.total or 0, number_right)

            if show_tax:
                if line.is_invoice:
                    iva = line.total * 0.13
                    total_iva = total_iva + iva
                    it = line.total * 0.03
                    total_it = total_it + it
                sheet.write(filas, 7, iva or 0, number_right)
                sheet.write(filas, 8, it or 0, number_right)
            margin = line.total - cost - iva - it
            total_margin = total_margin + margin
            sheet.write(filas, index_utilidad, margin or 0, number_right)

        if total > 0:
            filas += 1
            sheet.write(filas, 3, cost_total, number_right_bold)
            sheet.write(filas, 4, price_unit_total, number_right_bold)
            sheet.write(filas, 5, qty_total, number_right_bold)
            sheet.write(filas, 6, total, number_right_bold)
            if show_tax:
                sheet.write(filas, 7, total_iva, number_right_bold)
                sheet.write(filas, 8, total_it, number_right_bold)
            sheet.write(filas, index_utilidad, total_margin, number_right_bold)
            sheet.merge_range('A{0}:C{0}'.format(str(filas + 1)), 'Total', titulo1)
