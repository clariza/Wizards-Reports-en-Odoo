# -*- coding: utf-8 -*-
from odoo import api, fields, models
from odoo.exceptions import UserError
import datetime


class BankAccountBalancesReport(models.AbstractModel):
    _name = 'report.copelme_reports.bank_account_balances'
    _description = 'Bank Account Balances Report'
    _inherit = 'report.account_financial_report.abstract_report'

    def _get_report_values(self, docids, data):
        company = self.env['res.company'].browse(data['company_id'])

        bank_account_domain = [
            ('company_id', '=', data['company_id']),
            ('deprecated', '=', False)
        ]

        if data.get('account_code_from') and data.get('account_code_to'):
            bank_account_domain.extend([
                ('code', '>=', data['account_code_from']),
                ('code', '<=', data['account_code_to'])
            ])
        elif data.get('account_ids'):
            bank_account_domain.append(('id', 'in', data['account_ids']))

        bank_accounts = self.env['account.account'].search(bank_account_domain)

        bank_account_balances = []

        for account in bank_accounts:
            # Verificar primero si es cuenta en dólares
            is_usd_account = self._is_usd_account(account)

            if is_usd_account:
                # Solo calcular balance en USD para cuentas en dólares
                balance_usd = self._compute_account_balance(
                    account,
                    data['date_from'],
                    data['date_to'],
                    currency_id=account.currency_id.id if account.currency_id else False
                )

                bank_account_balances.append({
                    'id': account.id,
                    'code': account.code,
                    'name': account.name,
                    'balance_bs': 0.0,  # Mostrar 0 en BS para cuentas USD
                    'balance_usd': balance_usd,
                    'currency': account.currency_id.name if account.currency_id else 'USD',
                })
            else:
                # Calcular solo balance en BS para cuentas no USD
                balance_bs = self._compute_account_balance(
                    account,
                    data['date_from'],
                    data['date_to'],
                    currency_id=False
                )

                bank_account_balances.append({
                    'id': account.id,
                    'code': account.code,
                    'name': account.name,
                    'balance_bs': balance_bs,
                    'balance_usd': 0.0,  # Mostrar 0 en USD para cuentas BS
                    'currency': company.currency_id.name,
                })

        return {
            'doc_ids': data['wizard_id'],
            'doc_model': 'bank.account.balances.report.w',
            'docs': self.env['bank.account.balances.report.w'].browse(data['wizard_id']),
            'bank_account_balances': bank_account_balances,
            'company_name': company.name,
            'company_vat': company.vat,
            'date_from': data['date_from'],
            'date_to': data['date_to'],
            'account_code_from': data.get('account_code_from', ''),
            'account_code_to': data.get('account_code_to', ''),
        }

    def _is_usd_account(self, account):

        # Verificación por substring 'M/E' en el nombre
        if 'M/E' in account.name.upper():
            return True

        # Verificación por currency_id (USD)
        if account.currency_id and account.currency_id.name == 'USD':
            return True

        return False

    def _compute_account_balance(self, account, date_from, date_to, currency_id=False):
        """Compute the balance for an account between two dates, optionally in a specific currency"""
        domain = [
            ('account_id', '=', account.id),
            ('date', '>=', date_from),
            ('date', '<=', date_to),
            ('parent_state', '=', 'posted'),
        ]

        if currency_id:
            # For foreign currency, we need to consider the amount_currency field
            domain.append(('currency_id', '=', currency_id))
            lines = self.env['account.move.line'].search(domain)
            balance = sum(lines.mapped('amount_currency'))
        else:
            # For base currency (Bs), use debit/credit fields
            lines = self.env['account.move.line'].search(domain)
            debit = sum(lines.mapped('debit'))
            credit = sum(lines.mapped('credit'))
            balance = debit - credit

        return balance

    def _compute_initial_balance(self, account, date_from, currency_id=False):
        """Compute the initial balance up to date_from"""
        domain = [
            ('account_id', '=', account.id),
            ('date', '<', date_from),
            ('parent_state', '=', 'posted'),
        ]

        if currency_id:
            domain.append(('currency_id', '=', currency_id))
            lines = self.env['account.move.line'].search(domain)
            balance = sum(lines.mapped('amount_currency'))
        else:
            lines = self.env['account.move.line'].search(domain)
            debit = sum(lines.mapped('debit'))
            credit = sum(lines.mapped('credit'))
            balance = debit - credit

        return balance