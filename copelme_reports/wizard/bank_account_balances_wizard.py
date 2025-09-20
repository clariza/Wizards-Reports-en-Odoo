# -*- coding: utf-8 -*-

import time
import datetime
from odoo import api, fields, models
from odoo.exceptions import ValidationError
from odoo.tools import date_utils
from ast import literal_eval


class BankAccountBalancesReportWizard(models.TransientModel):
    _name = "bank.account.balances.report.w"
    _description = "Bank Account Balances Report Wizard"
    _inherit = "account_financial_report_abstract_wizard"

    date_range_id = fields.Many2one(comodel_name="date.range", string="Date range")
    date_from = fields.Date(required=True, default=lambda self: self._init_date_from())
    date_to = fields.Date(required=True, default=fields.Date.context_today)
    fy_start_date = fields.Date(compute="_compute_fy_start_date")

    account_ids = fields.Many2many(
        comodel_name="account.account",
        string="Filter accounts",
        required=False
    )

    account_code_from = fields.Many2one(
        comodel_name="account.account",
        string="From Account",
        help="Starting account in a range",
    )

    account_code_to = fields.Many2one(
        comodel_name="account.account",
        string="To Account",
        help="Ending account in a range",
    )

    current_datetime = fields.Char(
        string="Current Date",
        compute='_compute_current_datetime'
    )

    def _compute_current_datetime(self):
        for record in self:
            record.current_datetime = fields.Datetime.now().strftime('%d/%m/%Y %H:%M:%S')

    @api.onchange("account_code_from", "account_code_to")
    def on_change_account_range(self):
        if (
            self.account_code_from
            and self.account_code_from.code.isdigit()
            and self.account_code_to
            and self.account_code_to.code.isdigit()
        ):
            start_range = int(self.account_code_from.code)
            end_range = int(self.account_code_to.code)
            self.account_ids = self.env["account.account"].search(
                [("code", ">=", start_range), ("code", "<=", end_range)]
            )
            if self.company_id:
                self.account_ids = self.account_ids.filtered(
                    lambda a: a.company_id == self.company_id
                )

    def _init_date_from(self):
        today = fields.Date.context_today(self)
        company = self.company_id or self.env.company
        last_fsc_month = company.fiscalyear_last_month
        last_fsc_day = company.fiscalyear_last_day

        if (
            today.month < int(last_fsc_month)
            or today.month == int(last_fsc_month)
            and today.day <= last_fsc_day
        ):
            return time.strftime("%Y-01-01")
        else:
            return False

    @api.depends("date_from")
    def _compute_fy_start_date(self):
        for wiz in self:
            if wiz.date_from:
                date_from, date_to = date_utils.get_fiscal_year(
                    wiz.date_from,
                    day=self.company_id.fiscalyear_last_day,
                    month=int(self.company_id.fiscalyear_last_month),
                )
                wiz.fy_start_date = date_from
            else:
                wiz.fy_start_date = False

    @api.onchange("company_id")
    def onchange_company_id(self):
        if self.company_id and self.account_ids:
            self.account_ids = self.account_ids.filtered(
                lambda a: a.company_id == self.company_id
            )

    @api.onchange("date_range_id")
    def onchange_date_range_id(self):
        if self.date_range_id:
            self.date_from = self.date_range_id.date_start
            self.date_to = self.date_range_id.date_end

    def print_report(self):
        self.ensure_one()
        data = self._prepare_report_bank_account_balances()
        return self.env.ref('copelme_reports.action_report_bank_account_balances').report_action(self, data=data)

    def button_export_html(self):
        self.ensure_one()
        data = self._prepare_report_bank_account_balances()
        return self.env.ref('copelme_reports.action_report_bank_account_balances_html').report_action(self, data=data)

    def button_export_xlsx(self):
        self.ensure_one()
        data = self._prepare_report_bank_account_balances()
        return self.env.ref('copelme_reports.action_report_bank_account_balances_xlsx').report_action(self, data=data)

    def _prepare_report_bank_account_balances(self):
        self.ensure_one()
        return {
            "wizard_id": self.id,
            "date_from": self.date_from,
            "date_to": self.date_to,
            "company_id": self.company_id.id,
            "account_ids": self.account_ids.ids,
            "account_code_from": self.account_code_from.code if self.account_code_from else '',
            "account_code_to": self.account_code_to.code if self.account_code_to else '',
            "account_financial_report_lang": self.env.lang,
        }