# -*- coding: utf-8 -*-
from odoo import models, _
from odoo.tools import format_date
from datetime import datetime

class TrialBalanceXslx(models.AbstractModel):
    _name = "report.copelme_reports.report_trial_balance_xlsx"
    _description = "Trial Balance XLSX Report"
    _inherit = "report.account_financial_report.abstract_report_xlsx"

    def _get_report_name(self, report, data=False):
        return _("BALANCE DE COMPROBACION DE SUMAS Y SALDOS")

    def _get_report_columns(self, report):
        res = {
            0: {"header": _("Cuenta"), "field": "code", "width": 15},
            1: {"header": _("Descripcion Cuenta"), "field": "name", "width": 40},
            2: {
                "header": _("Inicial Bs"),
                "field": "initial_balance",
                "type": "amount",
                "width": 15,
            },
            3: {
                "header": _("Debe Bs"),
                "field": "debit",
                "type": "amount",
                "width": 15,
            },
            4: {
                "header": _("Haber Bs"),
                "field": "credit",
                "type": "amount",
                "width": 15,
            },
            5: {
                "header": _("Final Bs"),
                "field": "ending_balance",
                "type": "amount",
                "width": 15,
            },
        }

        if report.foreign_currency:
            res.update({
                6: {"header": _("Currency"), "field": "currency_name", "width": 10},
                7: {
                    "header": _("Ending Balance (Cur)"),
                    "field": "ending_currency_balance",
                    "type": "amount_currency",
                    "width": 15,
                },
            })
        return res

    def _get_report_filters(self, report):
        return []

    def _get_col_count_filter_name(self):
        return 0

    def _get_col_count_filter_value(self):
        return 0

    def _generate_report_content(self, workbook, report, data, report_data):
        res_data = self.env["report.copelme_reports.balance_copelme_sheet"]._get_report_values(
            docids=None, data=data
        )
        trial_balance = res_data["trial_balance"]
        company = res_data['res_company']
        sheet = report_data['sheet']
        num_columns = len(self._get_report_columns(report))

        # Formatos
        header_format = workbook.add_format({
            'bold': True, 'align': 'center', 'valign': 'vcenter',
            'font_size': 14, 'bg_color': '#F2F2F2'
        })
        company_format = workbook.add_format({
            'bold': True, 'align': 'left', 'font_size': 12
        })
        date_format = workbook.add_format({
            'bold': True, 'align': 'right', 'font_size': 12
        })
        subtitle_format = workbook.add_format({
            'bold': True, 'align': 'center', 'font_size': 12
        })
        amount_format = workbook.add_format({
            'num_format': '#,##0.00;[RED]-#,##0.00',
            'align': 'right'
        })
        zero_amount_format = workbook.add_format({
            'num_format': '#,##0.00',
            'align': 'right'
        })
        total_format = workbook.add_format({
            'bold': True, 'num_format': '#,##0.00',
            'align': 'right', 'top': 1, 'bg_color': '#F2F2F2'
        })
        total_label_format = workbook.add_format({
            'bold': True, 'align': 'left', 'top': 1,
            'bg_color': '#F2F2F2'
        })

        # Fila 0: Nombre de la compañía
        sheet.write(0, 0, company.name, company_format)

        # Fila 1: NIT (izquierda) y Fecha (columna 5 - Final Bs)
        if company.vat:
            sheet.write(1, 0, f"NIT: {company.vat}", company_format)

        current_date = datetime.now().strftime('%d/%m/%y')
        sheet.write(1, 5, current_date, date_format)  # Columna 5 = Final Bs

        # Fila 2: Título principal
        sheet.merge_range(2, 0, 2, num_columns - 1,
                          self._get_report_name(report),
                          header_format)

        # Fila 3: Subtítulo con período
        date_from = format_date(self.env, res_data['date_from'])
        date_to = format_date(self.env, res_data['date_to'])
        account_from = res_data.get('account_code_from', 'Inicial')
        account_to = res_data.get('account_code_to', 'Final')
        sheet.merge_range(3, 0, 3, num_columns - 1,
                          f"Perí: {date_from} - {date_to} | Cuen: {account_from} - {account_to}",
                          subtitle_format)

        # Iniciar contenido desde fila 5
        report_data['row_pos'] = 5
        self.write_array_header(report_data)

        # Variables para acumular totales
        total_initial = 0.0
        total_debit = 0.0
        total_credit = 0.0
        total_ending = 0.0
        total_ending_currency = 0.0

        for balance in trial_balance:
            if 'currency_id' in balance and balance['currency_id']:
                balance['currency_id'] = self.env['res.currency'].browse(balance['currency_id'])

            # Aplicar formato especial para valores cero
            initial_balance = balance.get('initial_balance', 0.0)
            ending_balance = balance.get('ending_balance', 0.0)

            precision = company.currency_id.rounding

            if abs(initial_balance) < precision:
                balance['initial_balance'] = abs(initial_balance)

            if abs(ending_balance) < precision:
                balance['ending_balance'] = abs(ending_balance)

            # Acumular totales
            total_initial += initial_balance
            total_debit += balance.get('debit', 0.0)
            total_credit += balance.get('credit', 0.0)
            total_ending += ending_balance
            if report.foreign_currency:
                total_ending_currency += balance.get('ending_currency_balance', 0.0)

            self.write_line(balance, report_data)

        # Escribir fila de totales
        row_pos = report_data['row_pos'] + 1

        precision = company.currency_id.rounding

        # Formatear totales para mostrar 0.00 sin signo cuando sea cero
        formatted_totals = {
            'initial': abs(total_initial) if abs(total_initial) < precision else total_initial,
            'debit': abs(total_debit) if abs(total_debit) < precision else total_debit,
            'credit': abs(total_credit) if abs(total_credit) < precision else total_credit,
            'ending': abs(total_ending) if abs(total_ending) < precision else total_ending,
            'ending_currency': abs(total_ending_currency) if abs(
                total_ending_currency) < precision else total_ending_currency,
        }

        # Escribir etiqueta de total
        sheet.write(row_pos, 0, "TOTAL GENERAL", total_label_format)
        sheet.write(row_pos, 1, "", total_label_format)

        # Escribir totales numéricos
        sheet.write_number(row_pos, 2, formatted_totals['initial'], total_format)
        sheet.write_number(row_pos, 3, formatted_totals['debit'], total_format)
        sheet.write_number(row_pos, 4, formatted_totals['credit'], total_format)
        sheet.write_number(row_pos, 5, formatted_totals['ending'], total_format)

        if report.foreign_currency:
            sheet.write(row_pos, 6, "", total_format)
            sheet.write_number(row_pos, 7, formatted_totals['ending_currency'], total_format)

    def write_line(self, line_object, report_data):
        if isinstance(line_object, dict):
            line_object = type('TempObject', (), line_object)
        return super(TrialBalanceXslx, self).write_line(line_object, report_data)