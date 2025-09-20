# -*- coding: utf-8 -*-
import calendar
import xlsxwriter
import pytz
from dateutil.relativedelta import relativedelta
from odoo import models,fields,api
from datetime import datetime, timedelta
from time import mktime
from datetime import date, datetime
from datetime import datetime, timedelta
import xlwt
from xlsxwriter.workbook import Workbook
from odoo.tools.translate import _
from io import BytesIO
from odoo.tools.image import image_data_uri
from urllib.request import urlopen
from time import mktime
import logging
from odoo.exceptions import UserError
_logger = logging.getLogger(__name__)
class as_cuadro_depresiciones_xlsx(models.AbstractModel):
    _name = 'report.btc_report_stock.report_valuation_xlsx.xlsx'
    _inherit = 'report.report_xlsx.abstract'
    _description = 'report to valuation'

    
    def generate_xlsx_report(self, workbook, data, lines):
        sheet = workbook.add_worksheet('INFORME DE STOCK')
        #estilos
        titulo1 = workbook.add_format({'font_size': 11,'font_name': 'Lucida Sans', 'align': 'center', 'text_wrap': True, 'bold':True,'color': '#4682B4' })
        titulo2 = workbook.add_format({'font_size': 10, 'align': 'center', 'text_wrap': True, 'bottom': True, 'top': True, 'bold':True })
        tituloAzul = workbook.add_format({'font_size': 12, 'align': 'center', 'bottom': True, 'top': True, 'right': True, 'left': True, 'bold':True,'color':'#ffffff','bg_color':'#4682B4','text_wrap': True,'border_color': '#ffffff'})
        titulo3 = workbook.add_format({'font_size': 10, 'align': 'right', 'text_wrap': True,'top': False, 'bold':True })
        titulo3_number = workbook.add_format({'font_size': 10, 'align': 'right', 'text_wrap': True, 'bottom': True, 'top': True, 'bold':True, 'num_format': '#,##0.00' })
        titulo4 = workbook.add_format({'font_size': 10, 'align': 'left', 'text_wrap': True, 'bottom': False, 'top': False, 'bold':True,'color':'#4682B4'})
        titulo10 =  workbook.add_format({'font_size': 10, 'align': 'left', 'text_wrap': True,'top': False, 'bold':True })
        titulo5 = workbook.add_format({'font_size': 10, 'align': 'center', 'text_wrap': True, 'bottom': False, 'top': False, 'left': False, 'right': False, 'bold':False })
        titulo9 = workbook.add_format({'font_size': 10, 'align': 'right', 'text_wrap': True, 'bottom': False, 'top': False, 'left': False, 'right': False, 'bold':False })
        titulo6 = workbook.add_format({'font_size': 10, 'align': 'center', 'text_wrap': True, 'bottom': False, 'top': False, 'left': False, 'right': False, 'bold':False, 'color': 'red'})
        titulo12 = workbook.add_format({'font_size': 10, 'align': 'right', 'text_wrap': True, 'bottom': False, 'top': False, 'left': False, 'right': False, 'bold':False, 'color': 'red'})
        titulo7 = workbook.add_format({'font_size': 10, 'align': 'left', 'text_wrap': True, 'bottom': False, 'top': False, 'left': False, 'right': False, 'bold':False})
        titulo8 = workbook.add_format({'font_size': 10, 'align': 'right', 'text_wrap': True, 'bottom': False, 'top': False, 'left': False, 'right': False, 'bold':False})

        number_left = workbook.add_format({'font_size': 12, 'align': 'left', 'num_format': '#,##0.00','text_wrap': True})
        number_right = workbook.add_format({'font_size': 12, 'align': 'right', 'num_format': '#,##0.00','text_wrap': True})
        number_right_bold = workbook.add_format({'font_size': 9, 'align': 'right', 'num_format': '#,##0.00', 'bold':True})
        number_right_col = workbook.add_format({'font_size': 9, 'align': 'right', 'num_format': '#,##0.00','bg_color': 'silver'})
        number_center = workbook.add_format({'font_size': 9, 'align': 'center', 'num_format': '#,##0.00'})
        number_right_col.set_locked(False)

        letter1 = workbook.add_format({'font_size': 9, 'align': 'left', 'text_wrap': True})
        letter2 = workbook.add_format({'font_size': 9, 'align': 'left', 'bold':True})
        letter3 = workbook.add_format({'font_size': 9, 'align': 'right', 'text_wrap': True,'font_size': 11,'font_name': 'Lucida Sans',})
        letter4 = workbook.add_format({'font_size': 9, 'align': 'left', 'text_wrap': True, 'bold': True})
        letter4C = workbook.add_format({'font_size': 9, 'align': 'left', 'text_wrap': True, 'bold': True,'color': '#000000','bg_color': '#F4F5F5','font_name': 'Lucida Sans', })
        letter4F = workbook.add_format({'font_size': 9, 'align': 'left', 'text_wrap': True, 'bold': True,'color': '#FFFFFF','bg_color': '#507AAA','font_name': 'Lucida Sans',})
        letter4G = workbook.add_format({'font_size': 9, 'align': 'center', 'text_wrap': True, 'bold': True,'color': '#000000'})
        letter4S = workbook.add_format({'font_size': 9, 'align': 'left', 'text_wrap': True, 'bold': True})
        letter41S = workbook.add_format({'font_size': 9, 'align': 'left', 'text_wrap': True})
        letter41Sr = workbook.add_format({'font_size': 9, 'align': 'left', 'text_wrap': True,'color': 'red'})

        color_cabecera_plomo=workbook.add_format({'font_size': 12, 'align': 'left', 'bold':True,'bg_color':'#A9A9A9'})
        color_cabecera_plomo2=workbook.add_format({'font_size': 12, 'align': 'right','bg_color':'#A9A9A9','num_format': '#,##0.00'})

        letter_locked = letter3
        letter_locked.set_locked(False)

        # Aqui definimos en los anchos de columna
        sheet.set_column('A:A',18, letter1)
        sheet.set_column('B:B',40, letter1)
        sheet.set_column('C:C',15, letter1)
        sheet.set_column('D:D',15, letter1)
        sheet.set_column('E:E',15, letter1)
        sheet.set_column('F:F',20, letter1)
        sheet.set_column('G:G',30, letter1)
        sheet.set_column('H:H',25, letter1)
        sheet.set_column('I:I',25, letter1)
        sheet.set_column('J:J',25, letter1)
        sheet.set_column('K:K',25, letter1)
        sheet.set_column('L:L',25, letter1)
        sheet.set_column('M:M',25, letter1)
        sheet.set_column('N:N',25, letter1)
        sheet.set_column('O:O',25, letter1)
        sheet.set_column('P:P',25, letter1)
        sheet.set_column('Q:Q',25, letter1)
        sheet.set_column('R:R',25, letter1)
        start_date = str(data['form']['to_date'])
        # end_date = str(data['form']['end_date'])
        if data['form']['show_forecast']:
            sheet.merge_range('A4:F4', 'NFORME DE PRODUCTO DE PRONÓSTICO DE STOCK', titulo1)
        if not data['form']['show_forecast']:
            sheet.merge_range('A4:F4', 'INFORME DE PRODUCTO EN STOCK', titulo1)
        sheet.merge_range('A5:F5', 'Inventario Fecha: ' + start_date, titulo2)
        fecha_actual=datetime.now().strftime('%d/%m/%Y %H:%M:%S') 
        sheet.merge_range('A6:C6', 'Fecha de Emisión ' + ':' + fecha_actual, number_left)
        url = image_data_uri(self.env.user.company_id.logo)
        image_data = BytesIO(urlopen(url).read())
        sheet.insert_image('A1:A4', url, {'image_data': image_data,'x_scale': 0.15, 'y_scale': 0.09})   

        filastitle=7

        sheet.write(filastitle, 0, 'CÓDIGO', tituloAzul)  
        sheet.write(filastitle, 1, 'DESCRIPCIÓN', tituloAzul)
        sheet.write(filastitle, 2, 'MARCA', tituloAzul)
        sheet.write(filastitle, 3, 'CANT', tituloAzul)   
        sheet.write(filastitle, 4, 'COSTO UNITARIO', tituloAzul)
        sheet.write(filastitle, 5, 'COSTO TOTAL', tituloAzul)

        domain = [('active', '=', True)]
        domain += [('type', '=', 'product')]
        if data['form']['product_brand_id']:
            domain += [('product_brand_id.id', '=', self.product_brand_id.id)]
        if data['form']['product_ids']:
            domain += [('id', 'in', self.product_ids.ids)]
        if data['form']['show_forecast']:
            domain += [('virtual_available', '<', 0)]
        else:
            domain += [('qty_available', '>=', 1)]
        obj_products = self.env['product.product'].search(domain, order='name asc') 
        obj_rp_products = []
        filas= 8
        tot_forecast = 0.00
        if data['form']['show_forecast']:
            for rec in obj_products:
                if rec.default_code:
                    sheet.write(filas, 0, rec.default_code, number_left)
                if rec.name:
                    sheet.write(filas, 1, rec.name, number_left)
                if rec.product_brand_id.name:
                    sheet.write(filas, 2, rec.product_brand_id.name, number_right)
                if rec.virtual_available:
                    sheet.write(filas, 3, rec.virtual_available, number_right)
                if rec.standard_price:
                    sheet.write(filas, 4, rec.standard_price, number_right)
                sheet.write(filas, 5, rec.virtual_available * rec.standard_price, number_right)
                filas+=1
                if data['form']['show_forecast']:
                    tot_forecast += rec.virtual_available * rec.standard_price
                if not data['form']['show_forecast']:
                    tot_forecast += rec.qty_available * rec.standard_price


        if not data['form']['show_forecast']:
            for rec in obj_products:
                if rec.default_code:
                    sheet.write(filas, 0, rec.default_code, number_left)
                if rec.name:
                    sheet.write(filas, 1, rec.name, number_left)
                if rec.product_brand_id.name:
                    sheet.write(filas, 2, rec.product_brand_id.name, number_right)
                if rec.virtual_available:
                    sheet.write(filas, 3, rec.virtual_available, number_right)
                if rec.standard_price:
                    sheet.write(filas, 4, rec.standard_price, number_right)
                sheet.write(filas, 5, rec.qty_available * rec.standard_price, number_right)
                filas+=1

                if data['form']['show_forecast']:
                    tot_forecast += rec.virtual_available * rec.standard_price
                if not data['form']['show_forecast']:
                    tot_forecast += rec.qty_available * rec.standard_price
            
        sheet.merge_range('A'+str(filas+1)+':E'+str(filas+1), 'TOTAL', color_cabecera_plomo)
        sheet.write(filas, 5, tot_forecast, color_cabecera_plomo2)
        
