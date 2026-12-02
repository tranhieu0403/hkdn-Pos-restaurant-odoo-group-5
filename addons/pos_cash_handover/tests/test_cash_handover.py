from types import SimpleNamespace
from unittest import SkipTest
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase


class TestPosCashHandover(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.config = cls.env["pos.config"].search(
            [("payment_method_ids.type", "=", "cash")],
            limit=1,
        )
        if not cls.config:
            raise SkipTest("Test requires a POS configuration with cash.")

        cls.cashier = cls.env["res.users"].with_context(
            no_reset_password=True
        ).create(
            {
                "name": "Handover Cashier Test",
                "login": "handover_cashier_test",
                "company_id": cls.env.company.id,
                "company_ids": [(6, 0, cls.env.companies.ids)],
                "group_ids": [
                    (6, 0, [
                        cls.env.ref("base.group_user").id,
                        cls.env.ref("point_of_sale.group_pos_user").id,
                    ])
                ],
            }
        )
        cls.other_cashier = cls.env["res.users"].with_context(
            no_reset_password=True
        ).create(
            {
                "name": "Other Handover Cashier Test",
                "login": "other_handover_cashier_test",
                "company_id": cls.env.company.id,
                "company_ids": [(6, 0, cls.env.companies.ids)],
                "group_ids": [
                    (6, 0, [
                        cls.env.ref("base.group_user").id,
                        cls.env.ref("point_of_sale.group_pos_user").id,
                    ])
                ],
            }
        )
        cls.manager = cls.env["res.users"].with_context(
            no_reset_password=True
        ).create(
            {
                "name": "Handover Manager Test",
                "login": "handover_manager_test",
                "company_id": cls.env.company.id,
                "company_ids": [(6, 0, cls.env.companies.ids)],
                "group_ids": [
                    (6, 0, [
                        cls.env.ref("base.group_user").id,
                        cls.env.ref("point_of_sale.group_pos_manager").id,
                    ])
                ],
            }
        )
        cash_method = cls.config.payment_method_ids.filtered(
            lambda method: method.type == "cash"
        )[:1]
        cls.statement = cls.env["account.bank.statement"].create(
            {
                "balance_start": 100000,
                "line_ids": [],
            }
        )
        cls.session = cls.env["pos.session"].create(
            {
                "config_id": cls.config.id,
                "user_id": cls.cashier.id,
                "state": "closed",
                "start_at": fields.Datetime.now(),
                "bank_statement_id": cls.statement.id,
                "payment_method_ids": [(6, 0, cash_method.ids)],
                "cash_handover_expected_cash": 100000,
                "cash_handover_expected_cash_set": True,
            }
        )
        cls.other_statement = cls.env["account.bank.statement"].create(
            {
                "balance_start": 200000,
                "line_ids": [],
            }
        )
        cls.other_session = cls.env["pos.session"].create(
            {
                "config_id": cls.config.id,
                "user_id": cls.other_cashier.id,
                "state": "closed",
                "start_at": fields.Datetime.now(),
                "bank_statement_id": cls.other_statement.id,
                "payment_method_ids": [(6, 0, cash_method.ids)],
                "cash_handover_expected_cash": 200000,
                "cash_handover_expected_cash_set": True,
            }
        )

    def _create_handover(self, cashier=None):
        return (
            self.env["pos.cash.handover"]
            .with_user(cashier or self.cashier)
            .create(
                {
                    "pos_session_id": self.session.id,
                    "counted_cash": 105000,
                }
            )
        )

    def _create_other_handover(self):
        return (
            self.env["pos.cash.handover"]
            .with_user(self.other_cashier)
            .create(
                {
                    "pos_session_id": self.other_session.id,
                    "counted_cash": 205000,
                }
            )
        )

    def test_create_difference_submit_and_confirm(self):
        handover = self._create_handover()
        self.assertEqual(handover.expected_cash, 100000)
        self.assertEqual(handover.difference, 5000)
        self.assertEqual(handover.state, "draft")

        handover.with_user(self.cashier).action_submit()
        self.assertEqual(handover.state, "submitted")
        self.assertEqual(handover.submitted_by, self.cashier)
        self.assertTrue(handover.submitted_at)

        with self.assertRaises(AccessError):
            handover.with_user(self.cashier).action_confirm()
        with self.assertRaises(UserError):
            handover.with_user(self.cashier).write({"counted_cash": 1})
        with self.assertRaises(UserError):
            handover.with_user(self.cashier).unlink()
        with self.assertRaises(UserError):
            handover.with_user(self.cashier).action_submit()

        handover.with_user(self.manager).action_confirm()
        self.assertEqual(handover.state, "confirmed")
        self.assertEqual(handover.confirmed_by, self.manager)
        self.assertTrue(handover.confirmed_at)

        with self.assertRaises(UserError):
            handover.with_user(self.manager).write({"counted_cash": 1})
        with self.assertRaises(UserError):
            handover.with_user(self.manager).unlink()

    def test_reject_duplicate_session(self):
        self._create_handover()
        with self.assertRaises(ValidationError):
            self._create_handover()
        with self.assertRaises(AccessError):
            (
                self.env["pos.cash.handover"]
                .with_user(self.cashier)
                .create(
                    {
                        "pos_session_id": self.other_session.id,
                        "counted_cash": 1,
                    }
                )
            )

    def test_reject_negative_count_and_invalid_transitions(self):
        with self.assertRaises(ValidationError):
            (
                self.env["pos.cash.handover"]
                .with_user(self.cashier)
                .create(
                    {
                        "pos_session_id": self.session.id,
                        "counted_cash": -1,
                    }
                )
            )
        with self.assertRaises(AccessError):
            self.session.with_user(self.cashier).write(
                {"cash_handover_expected_cash": 1}
            )

        handover = self._create_handover()
        with self.assertRaises(UserError):
            handover.with_user(self.manager).action_confirm()

    def test_rejects_closed_sessions_without_native_cash_snapshot(self):
        session = self.env["pos.session"].create(
            {
                "config_id": self.config.id,
                "user_id": self.cashier.id,
                "state": "closed",
                "start_at": fields.Datetime.now(),
            }
        )
        with self.assertRaises(ValidationError):
            (
                self.env["pos.cash.handover"]
                .with_user(self.cashier)
                .create(
                    {
                        "pos_session_id": session.id,
                        "counted_cash": 0,
                    }
                )
            )

    def test_only_closed_sessions_can_be_handed_over(self):
        session = SimpleNamespace(
            state="opened",
            ensure_one=lambda: None,
        )
        with self.assertRaises(ValidationError):
            self.env["pos.cash.handover"]._check_pos_session(session)

    def test_search_filter_and_group_by_fields_are_available(self):
        self._create_handover()
        self._create_other_handover()
        model = self.env["ir.model"]._get("pos.cash.handover")
        views = self.env["ir.ui.view"].search(
            [("model", "=", "pos.cash.handover")]
        )
        self.assertTrue(model)
        self.assertTrue(views.filtered(lambda view: "list" in view.name))
        self.assertTrue(views.filtered(lambda view: "form" in view.name))
        self.assertTrue(views.filtered(lambda view: "search" in view.name))
        search_view = views.filtered(
            lambda view: "search" in view.name
        )[:1]
        self.assertIn("group_by_state", search_view.arch_db)
        self.assertIn("group_by_session", search_view.arch_db)
        handovers = self.env["pos.cash.handover"]
        self.assertEqual(handovers.with_user(self.cashier).search_count([]), 1)
        self.assertEqual(
            handovers.with_user(self.other_cashier).search_count([]),
            1,
        )
        self.assertEqual(handovers.with_user(self.manager).search_count([]), 2)

    def test_expected_cash_uses_native_pos_closing_control_value(self):
        session_model = type(self.session)
        with patch.object(
            session_model,
            "get_closing_control_data",
            return_value={"default_cash_details": {"amount": 123456}},
        ):
            self.assertEqual(
                self.session._get_cash_handover_expected(),
                (True, 123456),
            )

    def test_cashless_session_closing_has_zero_expected_cash(self):
        non_cash_method = self.config.payment_method_ids.filtered(
            lambda method: method.type != "cash"
        )[:1]
        if not non_cash_method:
            raise SkipTest("Test requires a non-cash payment method.")
        session = self.env["pos.session"].create(
            {
                "config_id": self.config.id,
                "user_id": self.cashier.id,
                "state": "closed",
                "start_at": fields.Datetime.now(),
                "payment_method_ids": [(6, 0, non_cash_method.ids)],
            }
        )
        with patch.object(
            type(session),
            "get_closing_control_data",
            return_value={"default_cash_details": {}},
        ):
            self.assertEqual(
                session._get_cash_handover_expected(),
                (True, 0.0),
            )

    def test_cash_method_without_snapshot_stays_invalid(self):
        with patch.object(
            type(self.session),
            "get_closing_control_data",
            return_value={"default_cash_details": {}},
        ):
            self.assertEqual(
                self.session._get_cash_handover_expected(),
                (False, 0.0),
            )
