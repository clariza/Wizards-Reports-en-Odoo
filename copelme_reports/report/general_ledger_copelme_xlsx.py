# -*- coding: utf-8 -*-
from odoo import models
from odoo.exceptions import UserError
from datetime import datetime


class GeneralLedgerCopelmeXlsx(models.AbstractModel):
    _name = "report.copelme_reports.general_ledger_copelme_xlsx"
    _description = "General Ledger Copelme XLSX Report"
    _inherit = "report.account_financial_report.abstract_report_xlsx"

    def _get_report_name(self, report, data=False):
        return "Libro Mayor General"

    def _get_report_columns(self, report):
        columns = [
            {"header": "Ag", "field": "analytic_names", "width": 15},
            {"header": "Fecha", "field": "date", "width": 11},
            {"header": "Co", "field": "branch_code", "width": 8},
            {"header": "Ti", "field": "picking_type", "width": 8},
            {"header": "Pe", "field": "period", "width": 6},
            {"header": "Núm.", "field": "correlativo", "width": 10},
            {"header": "Docu", "field": "doc_numbers", "width": 10},
            {"header": "Ref.", "field": "ref", "width": 20},
            {"header": "Detalle", "field": "name", "width": 30},
            {
                "header": "Debe Bs",
                "field": "debit",
                "fieldInitialBalance": "initialDebit",
                "fieldFinalBalance": "finalDebit",
                "type": "amount",
                "width": 12,
            },
            {
                "header": "Haber Bs",
                "field": "credit",
                "fieldInitialBalance": "initialCredit",
                "fieldFinalBalance": "finalCredit",
                "type": "amount",
                "width": 12,
            },
            {
                "header": "Saldo",
                "field": "balance",
                "fieldInitialBalance": "initialBalance",
                "fieldFinalBalance": "finalBalance",
                "type": "amount",
                "width": 12,
            },
        ]
        return {index: column for index, column in enumerate(columns)}

    def _get_report_filters(self, report):
        return []  # Eliminamos los filtros que se mostraban debajo del subtítulo

    def _get_col_count_filter_name(self):
        return 1

    def _get_col_count_filter_value(self):
        return 3

    def _get_col_pos_initial_balance_label(self):
        return 5

    def _get_col_count_final_balance_name(self):
        return 5

    def _get_col_pos_final_balance_label(self):
        return 5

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
            row_pos, 10,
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

        subtitle = f"Periodo: {date_from} - {date_to} | Cuentas: {account_from} - {account_to}"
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
            account_ids=data.get('account_ids', []),
            account_code_from=data.get('account_code_from', ''),
            account_code_to=data.get('account_code_to', ''),
            document_number_ids=data.get('document_number_ids', []),
            branch_ids=data.get('branch_ids', []),
            analytic_account_ids=data.get('analytic_account_ids', []),
            company_id=data.get('company_id', False)
        )

        report_data = {
            "workbook": workbook,
            "sheet": workbook.add_worksheet("Libro Mayor General"[:31]),
            "columns": None,
            "row_pos": 0,  # Cambiado de "rowPos" a "row_pos"
            "formats": {
            "format_bold": workbook.add_format({"bold": True}),
                "format_right": workbook.add_format({"align": "right"}),
                "format_header_left": workbook.add_format({
                "bold": True, "border": True, "bg_color": "#FFFFCC"
                }),
                "format_header_center": workbook.add_format({
                "bold": True, "align": "center", "border": True, "bg_color": "#FFFFCC"
                }),
                "format_header_right": workbook.add_format({
                    "bold": True, "align": "right", "border": True, "bg_color": "#FFFFCC"
                }),
                "format_header_amount": workbook.add_format({
                    "bold": True, "border": True, "bg_color": "#FFFFCC"
                }),
                "format_amount": workbook.add_format({"num_format": "#,##0.00"}),
                "format_amount_bold": workbook.add_format({
                    "bold": True, "num_format": "#,##0.00"
                }),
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
        res_data = self.env["report.copelme_reports.general_ledger_copelme"]._get_report_values(docids=None, data=data)
        general_ledger = res_data["general_ledger_copelme"]

        for account in general_ledger:
            has_movements = (
                    len(account['move_lines']) > 0 or
                    account['init_bal']['debit'] != 0 or
                    account['init_bal']['credit'] != 0 or
                    account['init_bal']['balance'] != 0 or
                    account['fin_bal']['debit'] != 0 or
                    account['fin_bal']['credit'] != 0 or
                    account['fin_bal']['balance'] != 0
            )

            if not has_movements:
                continue

            self.write_array_title(
                f"{account['code']} - {account['name']}",
                report_data
            )

            self.write_array_header(report_data)

            initial_balance = {
                'date': False,
                'date_formatted': '',
                'analytic_names': '',
                'branch_code': '',
                'picking_type': '',
                'period': '',
                'correlativo': '',
                'doc_numbers': '',
                'ref': 'Saldo Inicial',
                'name': '',
                'debit': account['init_bal']['debit'],
                'credit': account['init_bal']['credit'],
                'balance': account['init_bal']['balance'],
                'initial_debit': account['init_bal']['debit'],
                'initial_credit': account['init_bal']['credit'],
                'initial_balance': account['init_bal']['balance'],
            }
            self.write_line_from_dict(initial_balance, report_data)

            current_balance = account['init_bal']['balance']

            for line in account['move_lines']:
                current_balance += line['debit'] - line['credit']
                line['balance'] = current_balance  # Actualizar balance acumulado
                self.write_line_from_dict(line, report_data)

            final_balance = {
                'date': False,
                'date_formatted': '',
                'analytic_names': '',
                'branch_code': '',
                'picking_type': '',
                'period': '',
                'correlativo': '',
                'doc_numbers': '',
                'ref': 'Saldo Final',
                'name': '',
                'debit': account['fin_bal']['debit'],
                'credit': account['fin_bal']['credit'],
                'balance': account['fin_bal']['balance'],
                'final_debit': account['fin_bal']['debit'],
                'final_credit': account['fin_bal']['credit'],
                'final_balance': account['fin_bal']['balance'],
            }
            self.write_ending_balance_from_dict(
                final_balance,
                f"{account['code']} - {account['name']}",
                "Saldo Final",
                report_data
            )

            report_data["row_pos"] += 2

    def write_ending_balance_from_dict(self, my_object, name, label, report_data):
        # Primero escribimos una línea en blanco
        for i in range(0, len(report_data["columns"])):
            report_data["sheet"].write(
                report_data["row_pos"],
                i,
                "",
                report_data["formats"]["format_default"],
            )

        # Escribimos el nombre de la cuenta
        row_count_name = self._get_col_count_final_balance_name()
        report_data["sheet"].merge_range(
            report_data["row_pos"],
            0,
            report_data["row_pos"],
            row_count_name - 1,
            name,
            report_data["formats"]["format_bold"],
        )

        # Escribimos el label "Saldo Final"
        col_pos_label = self._get_col_pos_final_balance_label()
        report_data["sheet"].write(
            report_data["row_pos"],
            col_pos_label,
            label,
            report_data["formats"]["format_bold"],
        )

        # Escribimos los valores de los saldos
        for col_pos, column in report_data["columns"].items():
            if column.get("field_final_balance"):
                value = my_object.get(column["field_final_balance"], 0.0)
                cell_type = column.get("type", "string")
                if cell_type == "amount":
                    report_data["sheet"].write_number(
                        report_data["row_pos"],
                        col_pos,
                        float(value),
                        report_data["formats"]["format_amount_bold"],
                    )

        report_data["row_pos"] += 1