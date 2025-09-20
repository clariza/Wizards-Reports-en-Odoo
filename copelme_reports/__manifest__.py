# -*- coding: utf-8 -*-

{
    "name": "Copelme Reports",
    "version": "2.0",
    "category": "Reporting",
    "summary": "Copelme Reports",
    "depends": ["btc_document_number_model", "account_financial_report"],
    "data": [
        "security/ir.model.access.csv",
        "report/templates/layouts.xml",
        "reports.xml",
        "report/templates/general_ledger_copelme.xml",
        "report/templates/bank_account_balances.xml",
        "report/templates/balance_copelme_sheet.xml",
        'report/trial_balance_xlsx.xml',
        "wizard/general_ledger_copelme_wizard_view.xml",
        "wizard/bank_account_balances_wizard_view.xml",
        "wizard/trial_balance_copelme_wizard_view.xml",
    ],
    "installable": True,
    "application": True,
    "auto_install": False,
    "license": "LGPL-3",
}
