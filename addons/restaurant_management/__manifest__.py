{
    "name": "Restaurant Management",
    "summary": "Manage restaurant dishes using Odoo products",
    "author": "Restaurant Management Project",
    "version": "20.0.1.2.0",
    "category": "Sales/Point of Sale",
    "license": "LGPL-3",
    "depends": ["point_of_sale", "pos_restaurant", "pos_cash_handover", "stock"],
    "data": [
        "security/ir.access.csv",
        "security/role_groups.xml",
        "data/restaurant_dishes.xml",
        "views/restaurant_menu_views.xml",
    ],
    "assets": {
        "point_of_sale._assets_pos": [
            "restaurant_management/static/src/pos/restaurant_session_info.js",
            "restaurant_management/static/src/pos/restaurant_session_info.xml",
            "restaurant_management/static/src/pos/restaurant_payment_cash.js",
            "restaurant_management/static/src/pos/restaurant_payment_cash.xml",
        ],
        "web.assets_backend": [
            "restaurant_management/static/src/dashboard/dashboard.js",
            "restaurant_management/static/src/dashboard/dashboard.xml",
            "restaurant_management/static/src/dashboard/dashboard.scss",
        ],
    },
    "application": True,
    "installable": True,
}
