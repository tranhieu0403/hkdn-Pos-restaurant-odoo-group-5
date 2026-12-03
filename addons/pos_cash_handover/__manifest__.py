{
    "name": "POS Cash Handover",
    "summary": "Track cashier cash handovers for closed POS sessions",
    "author": "Restaurant Management Project",
    "version": "20.0.2.2.0",
    "category": "Sales/Point of Sale",
    "license": "LGPL-3",
    "depends": ["point_of_sale", "mail"],
    "data": [
        "security/ir.access.csv",
        "data/pos_cash_handover_sequence.xml",
        "report/pos_cash_handover_report.xml",
        "wizard/pos_cash_handover_reject_wizard_views.xml",
        "views/pos_cash_handover_views.xml",
    ],
    "application": False,
    "installable": True,
}
