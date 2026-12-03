from datetime import timedelta

from odoo import Command, fields
from odoo.exceptions import AccessError
from odoo.tests import TransactionCase


class TestRestaurantDashboard(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.manager = cls.env["res.users"].with_context(
            no_reset_password=True
        ).create(
            {
                "name": "Dashboard Manager Test",
                "login": "dashboard_manager_test",
                "company_id": cls.env.company.id,
                "company_ids": [(6, 0, cls.env.companies.ids)],
                "group_ids": [
                    (
                        6,
                        0,
                        [
                            cls.env.ref("base.group_user").id,
                            cls.env.ref(
                                "restaurant_management.group_restaurant_manager"
                            ).id,
                        ],
                    )
                ],
            }
        )
        cls.cashier = cls.env["res.users"].with_context(
            no_reset_password=True
        ).create(
            {
                "name": "Dashboard Cashier Test",
                "login": "dashboard_cashier_test",
                "company_id": cls.env.company.id,
                "company_ids": [(6, 0, cls.env.companies.ids)],
                "group_ids": [
                    (
                        6,
                        0,
                        [
                            cls.env.ref("base.group_user").id,
                            cls.env.ref("point_of_sale.group_pos_user").id,
                        ],
                    )
                ],
            }
        )

    def test_cashier_cannot_access_dashboard(self):
        with self.assertRaises(AccessError):
            self.env["restaurant.management.dashboard"].with_user(
                self.cashier
            ).get_dashboard_data()

    def test_dashboard_handles_empty_sales_and_handovers(self):
        data = (
            self.env["restaurant.management.dashboard"]
            .with_user(self.manager)
            .get_dashboard_data()
        )
        self.assertEqual(len(data["chart_labels"]), 7)
        self.assertEqual(len(data["chart_values"]), 7)
        self.assertIn("cash_paid_today", data)
        self.assertIn("cash_shortage_today", data)
        self.assertIn("cash_surplus_today", data)
        self.assertIn("open_session_count", data)

    def test_pos_session_count_only_counts_today(self):
        config = self.env["pos.config"].search([], limit=1)
        if not config:
            config = self.env["pos.config"].create(
                {"name": "Dashboard Test POS"}
            )
        dashboard = self.env["restaurant.management.dashboard"].with_user(
            self.manager
        )
        before_count = dashboard.get_dashboard_data()["pos_session_count"]

        now = fields.Datetime.now()
        self.env["pos.session"].create(
            {
                "config_id": config.id,
                "user_id": self.cashier.id,
                "state": "closed",
                "start_at": now - timedelta(days=2),
            }
        )
        after_old_count = dashboard.get_dashboard_data()["pos_session_count"]
        self.assertEqual(after_old_count, before_count)

        self.env["pos.session"].create(
            {
                "config_id": config.id,
                "user_id": self.cashier.id,
                "state": "closed",
                "start_at": now,
            }
        )
        after_today_count = dashboard.get_dashboard_data()["pos_session_count"]
        self.assertEqual(after_today_count, before_count + 1)

    def test_dashboard_period_filter_and_top_dishes(self):
        category = self.env["pos.category"].create({"name": "Top Dish Cat"})
        dish_a = self.env["product.template"].create(
            {
                "name": "Phở đặc biệt test",
                "is_restaurant_dish": True,
                "restaurant_code": "TOP_A01",
                "pos_categ_ids": [Command.set(category.ids)],
                "list_price": 60000,
                "available_in_pos": True,
            }
        )
        dish_b = self.env["product.template"].create(
            {
                "name": "Trà chanh test",
                "is_restaurant_dish": True,
                "restaurant_code": "TOP_B01",
                "pos_categ_ids": [Command.set(category.ids)],
                "list_price": 15000,
                "available_in_pos": True,
            }
        )
        config = self.env["pos.config"].search([], limit=1)
        if not config:
            config = self.env["pos.config"].create(
                {"name": "Dashboard Top Dish POS"}
            )
        now = fields.Datetime.now()
        session = self.env["pos.session"].create(
            {
                "config_id": config.id,
                "user_id": self.cashier.id,
                "state": "closed",
                "start_at": now,
            }
        )
        self.env["pos.order"].create(
            {
                "session_id": session.id,
                "company_id": self.env.company.id,
                "date_order": now,
                "state": "paid",
                "amount_tax": 0,
                "amount_total": 195000,
                "amount_paid": 195000,
                "amount_return": 0,
                "lines": [
                    Command.create(
                        {
                            "product_id": dish_a.product_variant_id.id,
                            "qty": 3,
                            "price_unit": 60000,
                            "price_subtotal": 180000,
                            "price_subtotal_incl": 180000,
                        }
                    ),
                    Command.create(
                        {
                            "product_id": dish_b.product_variant_id.id,
                            "qty": 1,
                            "price_unit": 15000,
                            "price_subtotal": 15000,
                            "price_subtotal_incl": 15000,
                        }
                    ),
                ],
            }
        )
        self.env["pos.order"].create(
            {
                "session_id": session.id,
                "company_id": self.env.company.id,
                "date_order": now - timedelta(days=10),
                "state": "paid",
                "amount_tax": 0,
                "amount_total": 150000,
                "amount_paid": 150000,
                "amount_return": 0,
                "lines": [
                    Command.create(
                        {
                            "product_id": dish_b.product_variant_id.id,
                            "qty": 10,
                            "price_unit": 15000,
                            "price_subtotal": 150000,
                            "price_subtotal_incl": 150000,
                        }
                    ),
                ],
            }
        )

        dashboard = self.env["restaurant.management.dashboard"].with_user(
            self.manager
        )
        today_data = dashboard.get_dashboard_data("today")
        self.assertEqual(today_data["period"], "today")
        self.assertEqual(len(today_data["chart_labels"]), 24)
        self.assertEqual(today_data["top_dishes"][0]["code"], "TOP_A01")
        self.assertEqual(today_data["top_dishes"][0]["qty"], 3)

        week_data = dashboard.get_dashboard_data("7d")
        self.assertEqual(len(week_data["chart_labels"]), 7)
        self.assertEqual(week_data["top_dishes"][0]["code"], "TOP_A01")

        month_data = dashboard.get_dashboard_data("30d")
        self.assertEqual(len(month_data["chart_labels"]), 30)
        self.assertEqual(month_data["top_dishes"][0]["code"], "TOP_B01")
        self.assertEqual(month_data["top_dishes"][0]["qty"], 11)

    def test_dish_views_include_kanban_and_image_field(self):
        action = self.env.ref("restaurant_management.action_restaurant_dishes")
        self.assertIn("kanban", action.view_mode)
        form_view = self.env.ref(
            "restaurant_management.view_product_template_restaurant_form"
        )
        self.assertIn("image_1920", form_view.arch_db)
        kanban_view = self.env.ref(
            "restaurant_management.view_product_template_restaurant_kanban"
        )
        self.assertIn("image_128", kanban_view.arch_db)
