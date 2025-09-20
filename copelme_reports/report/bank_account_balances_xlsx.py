# -*- coding: utf-8 -*-
from odoo import models
from odoo.exceptions import UserError
from datetime import datetime


class BankAccountBalancesXlsxReport(models.AbstractModel):
    _name = "report.copelme_reports.bank_account_balances_xlsx"
    _description = "Bank Account Balances XLSX Report"
    _inherit = "report.account_financial_report.abstract_report_xlsx"

    def _get_report_name(self, report, data=False):
        return "Saldos de Cuentas Bancarias"

    def get_report_columns(self, report):
        columns = [
            {"header": "Cuenta", "field": "code", "width": 15},
            {"header": "Descripción", "field": "name", "width": 40},
            {
                "header": "Saldo Bs",
                "field": "balance_bs",
                "type": "amount",
                "width": 15,
            },
            {
                "header": "Saldo $us",
                "field": "balance_usd",
                "type": "amount",
                "width": 15,
            },
        ]
        return {index: column for index, column in enumerate(columns)}

    def _get_report_filters(self, report):
        return []  # Eliminamos los filtros que se mostraban debajo del subtítulo

    def _get_col_count_filter_name(self):
        return 1

    def _get_col_count_filter_value(self):
        return 3

    def _write_company_header(self, sheet, company, formats, row_pos):
        """Escribe el encabezado de la empresa con la fecha en columna Saldo"""
        # Nombre de la empresa
        sheet.merge_range(
            row_pos, 0, row_pos, 3,
            company.name,
            formats["format_bold"]
        )
        row_pos += 1

        current_date = datetime.now().strftime('%d/%m/%y')
        sheet.merge_range(
            row_pos, 0, row_pos, 3,
            f"NIT: {company.vat or ''}",
            formats["format_default"]
        )
        sheet.write(
            row_pos, 3,
            current_date,
            formats["format_header_right"]
        )
        row_pos += 2

        return row_pos

    def _write_report_title(self, title, report_data):
        company = self.env['res.company'].browse(self.env.context.get('company_id'))

        # Escribir encabezado de la empresa (con fecha en columna Saldo)
        row_pos = self._write_company_header(
            report_data["sheet"],
            company,
            report_data["formats"],
            report_data["row_pos"]
        )

        col_span = len(report_data["columns"]) - 1
        report_data["sheet"].merge_range(
            row_pos, 0, row_pos, col_span,
            title,
            report_data["formats"]["format_header_center"]
        )
        row_pos += 1

        date_from = self.env.context.get('date_from', '')
        date_to = self.env.context.get('date_to', '')
        account_from = self.env.context.get('account_code_from', '')
        account_to = self.env.context.get('account_code_to', '')

        subtitle = f"Periodo: {date_from} - {date_to}"
        if account_from and account_to:
            subtitle += f" | Cuentas: {account_from} - {account_to}"

        report_data["sheet"].merge_range(
            row_pos, 0, row_pos, col_span,
            subtitle,
            report_data["formats"]["format_header_center"]
        )
        row_pos += 2

        report_data["row_pos"] = row_pos

    def generate_xlsx_report(self, workbook, data, objects):
        self = self.with_context(
            date_from=data.get('date_from', ''),
            date_to=data.get('date_to', ''),
            account_code_from=data.get('account_code_from', ''),
            account_code_to=data.get('account_code_to', ''),
            company_id=data.get('company_id', False)
        )

        report_data = {
            "workbook": workbook,
            "sheet": workbook.add_worksheet(("Saldos Bancarios")[:31]),
            "columns": None,
            "row_pos": 0,
            "formats": {
                "format_bold": workbook.add_format({"bold": True}),
                "format_right": workbook.add_format({"align": "right"}),
                "format_header_left": workbook.add_format(
                    {"bold": True, "border": True, "bg_color": "#FFFFCC"}
                ),
                "format_header_center": workbook.add_format(
                    {"bold": True, "align": "center", "border": True, "bg_color": "#FFFFCC"}
                ),
                "format_header_right": workbook.add_format(
                    {"bold": True, "align": "right", "border": True, "bg_color": "#FFFFCC"}
                ),
                "format_header_amount": workbook.add_format(
                    {"bold": True, "border": True, "bg_color": "#FFFFCC"}
                ),
                "format_amount": workbook.add_format({"num_format": "#,##0.00"}),
                "format_amount_bold": workbook.add_format(
                    {"bold": True, "num_format": "#,##0.00"}
                ),
                "format_default": workbook.add_format(),
                "format_date": workbook.add_format({"num_format": "dd/mm/yyyy"}),
            }
        }

        # Configurar columnas
        report_data["columns"] = self._get_report_columns(objects[0])
        self._set_column_width(report_data)

        # Escribir título y filtros
        self._write_report_title(self._get_report_name(objects[0]), report_data)

        # Obtener datos del reporte
        report_obj = self.env['report.copelme_reports.bank_account_balances']
        report_values = report_obj._get_report_values(objects.ids, data)
        bank_accounts = report_values['bank_account_balances']

        # Escribir encabezados de columnas
        self.write_array_header(report_data)

        # Escribir datos de cuentas bancarias
        for account in bank_accounts:
            line_data = {
                'code': account['code'],
                'name': account['name'],
                'balance_bs': account['balance_bs'],
                'balance_usd': account['balance_usd'],
            }
            self.write_line_from_dict(line_data, report_data)
            report_data["row_pos"] += 1