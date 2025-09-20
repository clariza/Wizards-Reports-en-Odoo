# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import UserError
from datetime import date


class GeneralLedgerCopelmeReport(models.AbstractModel):
    _name = 'report.copelme_reports.general_ledger_copelme'
    _description = 'General Ledger Copelme Report'
    _inherit = 'report.account_financial_report.abstract_report'

    def _get_report_values(self, docids, data):
        company = self.env['res.company'].browse(data['company_id'])

        # Optimización: Pre-cargar USD rate en una sola consulta
        usd_rate = self._get_usd_rate(company)

        # Optimización: Obtener cuentas con prefetch
        accounts = self._get_accounts(data)

        # Optimización: Pre-cargar todas las cuentas analíticas de una vez
        analytic_accounts = self._preload_analytic_accounts(data)

        general_ledger = []
        for account in accounts:
            # Procesamiento optimizado por cuenta
            account_data = self._process_account_data(account, data, analytic_accounts, usd_rate)
            if account_data:
                general_ledger.append(account_data)

        return {
            'doc_ids': data['wizard_id'],
            'doc_model': 'general.ledger.copelme.report.w',
            'docs': self.env['general.ledger.copelme.report.w'].browse(data['wizard_id']),
            'general_ledger_copelme': general_ledger,
            'company_name': company.name,
            'company_vat': company.vat,
            'date_from': data['date_from'],
            'date_to': data['date_to'],
            'account_code_from': data.get('account_code_from', ''),
            'account_code_to': data.get('account_code_to', ''),
            'show_date': data.get('show_date', True),
            'usd_rate': usd_rate,
            'show_foreign_currency': data.get('show_foreign_currency', False),
        }

    def _get_usd_rate(self, company):
        usd_currency = self.env['res.currency'].search([('name', '=', 'USD')], limit=1)
        if not usd_currency:
            return 1.0

        rate = self.env['res.currency.rate'].search([
            ('currency_id', '=', usd_currency.id),
            ('company_id', '=', company.id),
            ('name', '<=', fields.Date.today())
        ], order='name desc', limit=1)
        return rate.inverse_company_rate if rate else 1.0

    def _preload_analytic_accounts(self, data):
        analytic_ids = data.get('analytic_account_ids', [])
        if not analytic_ids:
            return {}

        accounts = self.env['account.analytic.account'].browse(analytic_ids)
        return {acc.id: acc.name for acc in accounts}

    def _get_accounts(self, data):
        domain = [('company_id', '=', data['company_id'])]
        if data.get('account_ids'):
            domain.append(('id', 'in', data['account_ids']))
        elif data.get('account_code_from') and data.get('account_code_to'):
            domain += [
                ('code', '>=', data['account_code_from']),
                ('code', '<=', data['account_code_to'])
            ]
        return self.env['account.account'].search(domain)

    def _process_account_data(self, account, data, analytic_accounts, usd_rate):
        # Cálculo de balances inicial y final optimizados
        init_bal = self._compute_balance(
            account, data['date_from'],
            document_number_ids=data.get('document_number_ids'),
            branch_ids=data.get('branch_ids'),
            partner_ids=data.get('partner_ids'),
            analytic_account_ids=data.get('analytic_account_ids'),
            final=False
        )

        fin_bal = self._compute_balance(
            account, data['date_to'],
            document_number_ids=data.get('document_number_ids'),
            branch_ids=data.get('branch_ids'),
            partner_ids=data.get('partner_ids'),
            analytic_account_ids=data.get('analytic_account_ids'),
            final=True,
            init_bal=init_bal
        )

        move_lines = self._get_account_move_lines(account, data, analytic_accounts, init_bal['balance'])

        return {
            'id': account.id,
            'code': account.code,
            'name': account.name,
            'move_lines': move_lines,
            'init_bal': init_bal,
            'fin_bal': fin_bal,
            'usd_rate': usd_rate,
        }

    def _get_account_move_lines(self, account, data, analytic_accounts, initial_balance):
        domain = [
            ('account_id', '=', account.id),
            ('date', '>=', data['date_from']),
            ('date', '<=', data['date_to']),
            ('parent_state', '=', 'posted'),
        ]
        if data.get('company_id'):
            domain.append(('company_id', '=', data['company_id']))

        if data.get('document_number_ids'):
            domain.append(('document_number_ids', 'in', data['document_number_ids']))

        if data.get('branch_ids') and hasattr(self.env['account.move.line'], 'branch_id'):
            domain.append(('branch_id', 'in', data['branch_ids']))

        if data.get('partner_ids'):
            domain.append(('partner_id', 'in', data['partner_ids']))

        # Campos a obtener optimizados
        fields_to_fetch = [
            'id', 'date', 'debit', 'credit', 'name',
            'analytic_distribution', 'move_id', 'journal_id',
            'document_number_ids', 'ref','account_type'
        ]

        if hasattr(self.env['account.move.line'], 'branch_id'):
            fields_to_fetch.append('branch_id')

        # Obtener todas las líneas de una vez
        lines = self.env['account.move.line'].search_read(
            domain=domain,
            fields=fields_to_fetch,
            order='date, id'
        )

        if data.get('analytic_account_ids'):
            lines = self._filter_by_analytic_distribution(lines, data['analytic_account_ids'])

        # Pre-cargar todos los objetos relacionados necesarios
        move_ids = list({line['move_id'][0] for line in lines if line.get('move_id')})
        journal_ids = list({line['journal_id'][0] for line in lines if line.get('journal_id')})

        # Definir journals antes de usarlo
        journals = {j.id: j for j in self.env['account.journal'].browse(journal_ids)}
        moves = {m.id: m for m in self.env['account.move'].browse(move_ids)}

        # Pre-cargar códigos de sucursal si existen
        branch_codes = {}
        if hasattr(self.env['account.move.line'], 'branch_id'):
            branch_ids = list({line['branch_id'][0] for line in lines if line.get('branch_id')})
            if 'res.branch' in self.env:
                branches = self.env['res.branch'].browse(branch_ids)
                branch_codes = {b.id: b.code for b in branches}
            elif 'company.branches' in self.env:
                branches = self.env['company.branches'].browse(branch_ids)
                branch_codes = {b.id: b.code for b in branches}

        result = []
        balance = initial_balance

        for line in lines:
            actives_expense = ['asset_current', 'asset_receivable', 'asset_cash', 'asset_non_current',
                               'asset_prepayments','asset_fixed', 'expense_direct_cost', 'expense', 'expense_depreciation']
            pasives = ['liability_payable', 'liability_credit_card', 'liability_current', 'liability_non_current']
            capital_income = ['equity', 'equity_unaffected', 'income', 'income_other']

            if line['account_type'] in actives_expense:
                    balance_sign = line['debit'] - line['credit']
            elif line['account_type'] in pasives:
                balance_sign = line['credit'] - line['debit']
            elif line['account_type'] in capital_income:
                balance_sign = line['credit'] - line['debit']
            else:
                raise UserError(f"La cuenta contable no tiene un tipo de cuenta: '{line['name']}'.")

            # balance += line['debit'] - line['credit']
            balance += balance_sign

            # Procesamiento optimizado de datos
            move_id = line.get('move_id', [False])[0]
            journal_id = line.get('journal_id', [False])[0]

            doc_numbers = self._get_document_numbers(line)
            analytic_names = self._get_analytic_names(line, analytic_accounts)

            result.append({
                'id': line['id'],
                'date': line['date'],
                'date_formatted': fields.Date.from_string(line['date']).strftime('%d/%m/%Y'),
                'analytic_names': analytic_names,
                'branch_code': branch_codes.get(line.get('branch_id', [False])[0], ''),
                'picking_type': journals.get(journal_id, self.env['account.journal']).code,
                'period': fields.Date.from_string(line['date']).strftime('%m'),
                'correlativo': (moves.get(move_id, self.env['account.move']).name_number or '').split('-')[-1],
                'doc_numbers': doc_numbers,
                'ref': line.get('ref', ''),
                'name': line.get('name', ''),
                'debit': line['debit'],
                'credit': line['credit'],
                'balance': balance,
            })
        return result

    def _get_document_numbers(self, line):
        if not line.get('document_number_ids'):
            return ""

        if not hasattr(self.env['account.move.line'], 'document_number_ids'):
            return ""

        doc_numbers = self.env['account.move.line'].browse(line['id']).document_number_ids
        return ", ".join(doc_numbers.mapped('name'))

    def _get_analytic_names(self, line, analytic_accounts):
        if not line.get('analytic_distribution'):
            return ""

        analytic_keys = map(int, line['analytic_distribution'].keys())
        names = [analytic_accounts.get(key, '') for key in analytic_keys]
        return ", ".join(filter(None, names))

    def _filter_by_analytic_distribution(self, lines, analytic_account_ids):
        if not analytic_account_ids:
            return lines

        analytic_ids_set = set(analytic_account_ids)
        return [
            line for line in lines
            if line.get('analytic_distribution')
               and analytic_ids_set.intersection(map(int, line['analytic_distribution'].keys()))
        ]

    def _compute_balance(self, account, date_limit, document_number_ids=None,
                         branch_ids=None, partner_ids=None, analytic_account_ids=None, final=False, init_bal=None):
        domain = [
            ('account_id', '=', account.id),
            ('date', '<=' if final else '<', date_limit),
            ('parent_state', '=', 'posted'),
        ]

        if document_number_ids:
            domain.append(('document_number_ids', 'in', document_number_ids))

        if branch_ids and hasattr(self.env['account.move.line'], 'branch_id'):
            domain.append(('branch_id', 'in', branch_ids))

        if partner_ids and hasattr(self.env['account.move.line'], 'partner_id'):
            domain.append(('partner_id', 'in', partner_ids))

        lines_data = self.env['account.move.line'].read_group(
            domain=domain,
            fields=['debit:sum', 'credit:sum'],
            groupby=[]
        )

        debit = lines_data[0]['debit'] if lines_data and lines_data[0]['debit'] else 0.0
        credit = lines_data[0]['credit'] if lines_data and lines_data[0]['credit'] else 0.0

        # if final and init_bal:
        #     debit += init_bal.get('debit', 0.0)
        #     credit += init_bal.get('credit', 0.0)

        actives_expense = ['asset_current', 'asset_receivable', 'asset_cash', 'asset_non_current', 'asset_prepayments',
                   'asset_fixed','expense_direct_cost', 'expense', 'expense_depreciation']
        pasives = ['liability_payable', 'liability_credit_card', 'liability_current', 'liability_non_current']
        capital_income = ['equity', 'equity_unaffected','income', 'income_other']

        if account.account_type in actives_expense:
            balance_sign = debit - credit
        elif account.account_type in pasives:
            balance_sign = credit - debit
        elif account.account_type in capital_income:
            balance_sign = credit - debit
        else:
            raise UserError(f"La cuenta contable no tiene un tipo de cuenta: '{account.name}'.")

        return {
            'debit': debit,
            'credit': credit,
            'balance': balance_sign,
            # 'balance': debit - credit,
        }
