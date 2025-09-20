{
    "name": "Purchase Report Stock",
    "version": "14.0.12",
    "category": "Hidden",
    "development_status": "Beta",
    'author': "BanticSoftware S.R.L.",
    'website': "http://www.banticsoftware.com",

    "depends": [    
        #"product_brand",
        "btc_stock",
    ],
    "data": [
        'data/data.xml',
        'security/ir.model.access.csv',
        "views/stock_picking_views.xml",
        "report/report_stockinventory.xml",
        "report/report_picking.xml",
        "report/report_menu.xml",
        "report/rp_stock_product.xml",
        "report/rp_sale_margin.xml",
        "report/rp_product_margin.xml",
        "wizard/wizard_stock_valuation_rp.xml",
        "wizard/wizard_sale_margin_rp.xml",
        "wizard/wizard_product_margin_rp.xml",
    ],

    "application": False,
    "auto_install": False,
    "installable": True,
    "license": "AGPL-3",

}
