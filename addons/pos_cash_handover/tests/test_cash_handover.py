from types import SimpleNamespace
from unittest import SkipTest
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase

from odoo.addons.point_of_sale.models.pos_session import PosSession as NativePosSession


class TestPosCashHandover(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.config = cls.env["pos.config"].search(
            [("payment_method_ids.type", "=", "cash")],
            limit=1,
        )
        if not cls.config:
            cash_journal = cls.env["account.journal"].search(
                [
                    ("company_id", "=", cls.env.company.id),
                    ("type", "=", "cash"),
                ],
                limit=1,
            )
            if not cash_journal:
                raise SkipTest("Test requires a cash journal in the company.")
            cash_method = cls.env["pos.payment.method"].search(
                [
                    ("company_id", "=", cls.env.company.id),
                    ("journal_id", "=", cash_journal.id),
                ],
                limit=1,
            ) or cls.env["pos.payment.method"].create(
                {
                    "name": "Cash Test Method",
                    "type": "cash",
                    "journal_id": cash_journal.id,
                    "company_id": cls.env.company.id,
                }
            )
            payment_method_ids = [cash_method.id]
            bank_journal = cls.env["account.journal"].search(
                [
                    ("company_id", "=", cls.env.company.id),
                    ("type", "=", "bank"),
                ],
                limit=1,
            )
            if bank_journal:
                bank_method = cls.env["pos.payment.method"].search(
                    [
                        ("company_id", "=", cls.env.company.id),
                        ("journal_id", "=", bank_journal.id),
                    ],
                    limit=1,
                ) or cls.env["pos.payment.method"].create(
                    {
                        "name": "Bank Test Method",
                        "type": "bank",
                        "journal_id": bank_journal.id,
                        "company_id": cls.env.company.id,
                    }
                )
                payment_method_ids.append(bank_method.id)
            cls.config = cls.env["pos.config"].create(
                {
                    "name": "Handover Test POS",
                    "company_id": cls.env.company.id,
                    "payment_method_ids": [(6, 0, payment_method_ids)],
                    "cash_control": True,
                }
            )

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
            handover.with_user(self.cashier).write({"counted_cash": 1})
        with self.assertRaises(UserError):
            handover.with_user(self.cashier).unlink()

    def test_reject_duplicate_session(self):
        self._create_handover()
        with self.assertRaises(ValidationError):
            self._create_handover()

    def test_cashier_cannot_create_handover_for_another_cashier(self):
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

    def test_manager_can_view_but_not_create_or_edit_drafts(self):
        handover = self._create_handover()
        self.assertEqual(
            self.env["pos.cash.handover"]
            .with_user(self.manager)
            .search_count([("id", "=", handover.id)]),
            1,
        )
        with self.assertRaises(AccessError):
            (
                self.env["pos.cash.handover"]
                .with_user(self.manager)
                .create(
                    {
                        "pos_session_id": self.other_session.id,
                        "counted_cash": 1,
                    }
                )
            )
        with self.assertRaises(AccessError):
            handover.with_user(self.manager).write({"counted_cash": 1})

    def test_difference_marks_cash_shortage_as_negative(self):
        handover = self._create_handover()
        handover.with_user(self.cashier).write({"counted_cash": 98000})
        self.assertEqual(handover.expected_cash, 100000)
        self.assertEqual(handover.difference, -2000)

    def test_cashier_cannot_create_handover_for_open_session(self):
        config = self.env["pos.config"].create(
            {
                "name": "Handover Open Session Test",
                "company_id": self.config.company_id.id,
                "closing_journal_id": self.config.closing_journal_id.id,
                "payment_method_ids": [(5, 0, 0)],
                "pricelist_id": self.config.pricelist_id.id,
                "picking_type_id": self.config.picking_type_id.id,
                "default_partner_id": self.config.default_partner_id.id,
            }
        )
        open_statement = self.env["account.bank.statement"].create(
            {
                "balance_start": 0,
                "line_ids": [],
            }
        )
        open_session = self.env["pos.session"].create(
            {
                "config_id": config.id,
                "user_id": self.cashier.id,
                "state": "opened",
                "start_at": fields.Datetime.now(),
                "bank_statement_id": open_statement.id,
                "payment_method_ids": [
                    (6, 0, config.payment_method_ids.ids)
                ],
            }
        )
        with self.assertRaises(ValidationError):
            (
                self.env["pos.cash.handover"]
                .with_user(self.cashier)
                .create(
                    {
                        "pos_session_id": open_session.id,
                        "counted_cash": 0,
                    }
                )
            )

    def test_expected_cash_uses_native_pos_closing_control_value(self):
        cash_method = self.session.payment_method_ids.filtered(
            lambda method: method.type == "cash"
        )
        with patch.object(
            type(self.session),
            "get_closing_control_data",
            return_value={
                "default_cash_details": {
                    "id": cash_method.id,
                    "amount": 123456,
                }
            },
        ):
            self.assertEqual(
                self.session._get_cash_handover_expected(),
                (True, 123456),
            )

    def test_handover_stores_native_opening_and_cash_payment_totals(self):
        cash_method = self.session.payment_method_ids.filtered(
            lambda method: method.type == "cash"
        )
        native_details = {
            "id": cash_method.id,
            "amount": 200000,
            "opening": 50000,
            "payment_amount": 150000,
        }
        with patch.object(
            type(self.session),
            "_get_cash_handover_reconciliation",
            return_value=(True, native_details),
        ):
            handover = self._create_handover()

        self.assertEqual(handover.opening_cash, 50000)
        self.assertEqual(handover.cash_sales, 150000)
        self.assertEqual(handover.expected_cash, 200000)

    def test_expected_cash_matches_native_session_reconciliation(self):
        native_cash_details = self.session.get_closing_control_data()[
            "default_cash_details"
        ]
        is_valid, expected_cash = (
            self.session._get_cash_handover_expected()
        )
        self.assertIn("amount", native_cash_details)
        self.assertTrue(is_valid)
        self.assertEqual(expected_cash, native_cash_details["amount"])

    def test_native_zero_expected_cash_is_valid(self):
        cash_method = self.session.payment_method_ids.filtered(
            lambda method: method.type == "cash"
        )
        with patch.object(
            type(self.session),
            "get_closing_control_data",
            return_value={
                "default_cash_details": {
                    "id": cash_method.id,
                    "amount": 0.0,
                }
            },
        ):
            self.assertEqual(
                self.session._get_cash_handover_expected(),
                (True, 0.0),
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
        first = self._create_handover()
        second = self._create_other_handover()
        created_ids = [first.id, second.id]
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
        self.assertEqual(
            handovers.with_user(self.cashier).search_count(
                [("id", "in", created_ids)]
            ),
            1,
        )
        self.assertEqual(
            handovers.with_user(self.other_cashier).search_count(
                [("id", "in", created_ids)]
            ),
            1,
        )
        self.assertEqual(
            handovers.with_user(self.manager).search_count(
                [("id", "in", created_ids)]
            ),
            2,
        )

    def test_cashless_session_without_cash_method_is_not_eligible(self):
        non_cash_method = self.config.payment_method_ids.filtered(
            lambda method: method.type != "cash"
        )[:1]
        if not non_cash_method:
            raise SkipTest("Test requires a non-cash payment method.")
        statement = self.env["account.bank.statement"].create(
            {
                "balance_start": 0,
                "line_ids": [],
            }
        )
        session = self.env["pos.session"].create(
            {
                "config_id": self.config.id,
                "user_id": self.cashier.id,
                "state": "closed",
                "start_at": fields.Datetime.now(),
                "payment_method_ids": [(6, 0, non_cash_method.ids)],
                "bank_statement_id": statement.id,
            }
        )
        with patch.object(
            type(session),
            "get_closing_control_data",
            return_value={"default_cash_details": {}},
        ):
            self.assertEqual(
                session._get_cash_handover_expected(),
                (False, None),
            )

    def test_cash_method_without_snapshot_stays_invalid(self):
        with patch.object(
            type(self.session),
            "get_closing_control_data",
            return_value={"default_cash_details": {}},
        ):
            self.assertEqual(
                self.session._get_cash_handover_expected(),
                (False, None),
            )

    def test_multiple_cash_methods_make_session_ineligible(self):
        with patch.object(
            type(self.config),
            "_get_cash_payment_method",
            side_effect=UserError("Multiple cash methods"),
        ):
            self.assertEqual(
                self.session._get_cash_handover_expected(),
                (False, None),
            )

    def test_close_captures_native_cash_after_successful_close(self):
        def close_native_session(session, payment_method_closing=None):
            session.sudo().write({"state": "closed"})
            return {"status": True}

        def get_closing_data(session):
            self.assertEqual(session.state, "closed")
            cash_method = session.payment_method_ids.filtered(
                lambda method: method.type == "cash"
            )
            return {
                "default_cash_details": {
                    "id": cash_method.id,
                    "amount": 456789,
                }
            }

        with (
            patch.object(
                NativePosSession,
                "close_session_from_ui",
                close_native_session,
            ),
            patch.object(
                type(self.session),
                "get_closing_control_data",
                get_closing_data,
            ),
        ):
            result = self.session.with_user(self.cashier).close_session_from_ui(
                {}
            )

        self.assertTrue(result["status"])
        self.assertEqual(self.session.cash_handover_expected_cash, 456789)
        self.assertTrue(self.session.cash_handover_expected_cash_set)

    def test_handover_actions_return_valid_window_actions(self):
        list_action = (
            self.env["pos.session"]
            .with_user(self.cashier)
            .action_open_handover_eligible_sessions()
        )
        self.assertEqual(list_action["type"], "ir.actions.act_window")
        self.assertEqual(list_action["res_model"], "pos.session")
        cashier_session_ids = list_action["domain"][0][2]
        self.assertIn(self.session.id, cashier_session_ids)
        self.assertNotIn(self.other_session.id, cashier_session_ids)

        manager_action = (
            self.env["pos.session"]
            .with_user(self.manager)
            .action_open_handover_eligible_sessions()
        )
        manager_session_ids = manager_action["domain"][0][2]
        self.assertIn(self.session.id, manager_session_ids)
        self.assertIn(self.other_session.id, manager_session_ids)
        with self.assertRaises(AccessError):
            self.other_session.with_user(
                self.manager
            ).action_create_cash_handover()

        form_action = self.session.with_user(
            self.cashier
        ).action_create_cash_handover()
        self.assertEqual(form_action["type"], "ir.actions.act_window")
        self.assertEqual(form_action["res_model"], "pos.cash.handover")
        self.assertEqual(
            form_action["context"]["default_pos_session_id"],
            self.session.id,
        )

    def test_cashier_center_action_scopes_sessions_and_handover_state(self):
        handover = self._create_handover()
        center = (
            self.env["pos.session"]
            .with_user(self.cashier)
            .action_open_cashier_handover_center()
        )
        self.assertEqual(center["type"], "ir.actions.client")
        self.assertEqual(center["tag"], "display_notification")
        self.assertIn("đã đóng", center["params"]["message"])

        session = self.session.with_user(self.cashier)
        session._compute_cash_handover_id()
        self.assertEqual(session.cash_handover_id, handover)
        self.assertEqual(session.cash_handover_state, "draft")

        form_action = session.action_open_cash_handover()
        self.assertEqual(form_action["res_model"], "pos.cash.handover")
        self.assertEqual(form_action["res_id"], handover.id)

    def test_manager_can_open_existing_handover_from_session(self):
        handover = self._create_handover()
        action = self.session.with_user(
            self.manager
        ).action_open_cash_handover()
        self.assertEqual(action["res_model"], "pos.cash.handover")
        self.assertEqual(action["res_id"], handover.id)
        with self.assertRaises(AccessError):
            self.other_session.with_user(
                self.manager
            ).action_open_cash_handover()

    def test_cashier_can_edit_counted_cash_and_note_in_draft(self):
        handover = self._create_handover()
        with self.assertRaises(UserError):
            handover.with_user(self.cashier).write(
                {"handover_date": fields.Date.today()}
            )
        handover.with_user(self.cashier).write(
            {"counted_cash": 110000, "note": "Đã đối chiếu tiền mặt"}
        )
        self.assertEqual(handover.counted_cash, 110000)
        self.assertEqual(handover.note, "Đã đối chiếu tiền mặt")

    def test_existing_draft_removes_session_from_eligible_list(self):
        self._create_handover()
        action = (
            self.env["pos.session"]
            .with_user(self.cashier)
            .action_open_handover_eligible_sessions()
        )
        self.assertEqual(action["type"], "ir.actions.client")
        self.assertEqual(action["tag"], "display_notification")

    def test_create_action_and_onchange_populate_opening_and_cash_sales(self):
        cash_method = self.session.payment_method_ids.filtered(
            lambda method: method.type == "cash"
        )
        native_details = {
            "id": cash_method.id,
            "amount": 250000,
            "opening": 100000,
            "payment_amount": 150000,
        }
        with patch.object(
            type(self.session),
            "_get_cash_handover_reconciliation",
            return_value=(True, native_details),
        ):
            form_action = self.session.with_user(
                self.cashier
            ).action_create_cash_handover()
            self.assertEqual(
                form_action["context"]["default_opening_cash"], 100000
            )
            self.assertEqual(
                form_action["context"]["default_cash_sales"], 150000
            )
            self.assertEqual(
                form_action["context"]["default_expected_cash"], 250000
            )

            draft = self.env["pos.cash.handover"].new(
                {"pos_session_id": self.session.id}
            )
            draft._onchange_pos_session_id()
            self.assertEqual(draft.opening_cash, 100000)
            self.assertEqual(draft.cash_sales, 150000)
            self.assertEqual(draft.expected_cash, 250000)

    def test_manager_reject_returns_to_draft_and_cashier_can_resubmit(self):
        handover = self._create_handover()
        with self.assertRaises(UserError):
            handover.with_user(self.manager).action_reject("Chưa gửi")

        handover.with_user(self.cashier).action_submit()

        with self.assertRaises(AccessError):
            handover.with_user(self.cashier).action_reject("Tự trả về")
        with self.assertRaises(ValidationError):
            handover.with_user(self.manager).action_reject("   ")

        wizard_action = handover.with_user(
            self.manager
        ).action_open_reject_wizard()
        self.assertEqual(wizard_action["type"], "ir.actions.act_window")
        self.assertEqual(
            wizard_action["res_model"], "pos.cash.handover.reject.wizard"
        )
        self.assertEqual(wizard_action["target"], "new")

        wizard = (
            self.env["pos.cash.handover.reject.wizard"]
            .with_user(self.manager)
            .create(
                {
                    "handover_id": handover.id,
                    "reason": "Kiểm tra lại tờ 50.000đ",
                }
            )
        )
        wizard.action_confirm_reject()

        self.assertEqual(handover.state, "draft")
        self.assertEqual(handover.rejected_by, self.manager)
        self.assertTrue(handover.rejected_at)
        self.assertEqual(handover.reject_reason, "Kiểm tra lại tờ 50.000đ")
        self.assertTrue(
            any(
                "Kiểm tra lại tờ 50.000đ" in (msg.body or "")
                for msg in handover.message_ids
            )
        )

        handover.with_user(self.cashier).write({"counted_cash": 100000})
        handover.with_user(self.cashier).action_submit()
        self.assertEqual(handover.state, "submitted")
        self.assertFalse(handover.reject_reason)
        self.assertFalse(handover.rejected_by)

        handover.with_user(self.manager).action_confirm()
        with self.assertRaises(UserError):
            handover.with_user(self.manager).action_reject("Không thể trả")

    def test_chatter_message_post_and_report_rendering(self):
        handover = self._create_handover()
        handover.with_user(self.cashier).message_post(
            body="Thu ngân ghi chú đối soát"
        )
        handover.with_user(self.manager).message_post(
            body="Quản lý đã xem phiếu"
        )
        bodies = " ".join(msg.body or "" for msg in handover.message_ids)
        self.assertIn("Thu ngân ghi chú đối soát", bodies)
        self.assertIn("Quản lý đã xem phiếu", bodies)

        report_action = handover.with_user(
            self.cashier
        ).action_print_handover()
        self.assertEqual(report_action["type"], "ir.actions.report")
        self.assertEqual(
            report_action["report_name"],
            "pos_cash_handover.report_cash_handover_document",
        )

        html, _fmt = self.env["ir.actions.report"]._render_qweb_html(
            "pos_cash_handover.report_cash_handover_document", [handover.id]
        )
        rendered = html.decode("utf-8")
        self.assertIn("BIÊN BẢN BÀN GIAO TIỀN MẶT CA POS", rendered)
        self.assertIn(handover.name, rendered)
