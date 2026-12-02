{
    "name": "POS Cash Handover",
    "summary": "Track cashier cash handovers for closed POS sessions",
    "author": "Restaurant Management Project",
    "version": "20.0.1.0.0",
    "category": "Sales/Point of Sale",
    "license": "LGPL-3",
    "depends": ["point_of_sale"],
    "data": [
        "security/ir.access.csv",
        "data/pos_cash_handover_sequence.xml",
        "views/pos_cash_handover_views.xml",
    ],
    "application": False,
    "installable": True,
}
