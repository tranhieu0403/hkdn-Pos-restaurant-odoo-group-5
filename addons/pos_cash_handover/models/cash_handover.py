from odoo import SUPERUSER_ID, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class PosSession(models.Model):
    _inherit = "pos.session"

    cash_handover_expected_cash = fields.Monetary(
        string="Expected Cash at POS Close",
        currency_field="currency_id",
        readonly=True,
        copy=False,
    )
    cash_handover_expected_cash_set = fields.Boolean(
        string="Cash Handover Expected Amount Captured",
        readonly=True,
        copy=False,
    )
    cash_handover_ids = fields.One2many(
        "pos.cash.handover",
        "pos_session_id",
        string="Cash Handovers",
    )
    cash_handover_available_expected_cash = fields.Monetary(
        string="Tiền mặt dự kiến",
        currency_field="currency_id",
        compute="_compute_cash_handover_available_expected_cash",
    )
    cash_handover_id = fields.Many2one(
        "pos.cash.handover",
        string="Phiếu bàn giao",
        compute="_compute_cash_handover_id",
    )
    cash_handover_state = fields.Selection(
        [
            ("draft", "Nháp"),
            ("submitted", "Đã gửi"),
            ("confirmed", "Đã xác nhận"),
        ],
        string="Trạng thái phiếu",
        compute="_compute_cash_handover_id",
    )

    def _get_cash_handover_expected(self):
        is_valid, cash_details = self._get_cash_handover_reconciliation()
        return is_valid, cash_details.get("amount") if is_valid else None

    def _get_cash_handover_reconciliation(self):
        self.ensure_one()
        if self.state != "closed" or not self.bank_statement_id:
            return False, {}

        cash_methods = self.payment_method_ids.filtered(
            lambda method: method.type == "cash"
        )
        try:
            configured_cash_method = self.config_id._get_cash_payment_method()
        except UserError:
            return False, {}
        if (
            len(cash_methods) != 1
            or configured_cash_method != cash_methods
        ):
            return False, {}

        cash_method = cash_methods
        journal = cash_method.journal_id
        if (
            not journal
            or journal.type != "cash"
            or journal.company_id != self.company_id
        ):
            return False, {}

        cash_details = self.with_user(SUPERUSER_ID).get_closing_control_data().get(
            "default_cash_details"
        )
        if (
            not cash_details
            or cash_details.get("id") != cash_method.id
            or cash_details.get("amount") is None
        ):
            return False, {}
        return True, cash_details

    @api.depends(
        "state",
        "payment_method_ids",
        "bank_statement_id",
        "bank_statement_id.balance_end",
        "order_ids.payment_ids.amount",
        "cash_handover_ids",
    )
    def _compute_cash_handover_available_expected_cash(self):
        for session in self:
            is_valid, expected_cash = session._get_cash_handover_expected()
            session.cash_handover_available_expected_cash = (
                expected_cash if is_valid else False
            )

    @api.depends("cash_handover_ids")
    def _compute_cash_handover_id(self):
        for session in self:
            handover = session.cash_handover_ids[:1]
            session.cash_handover_id = handover
            session.cash_handover_state = (
                handover.state if handover else False
            )

    def close_session_from_ui(self, payment_method_closing={}):
        self.ensure_one()
        result = super().close_session_from_ui(payment_method_closing)
        if result.get("status") and self.state == "closed":
            is_valid, expected_cash = self._get_cash_handover_expected()
            if is_valid:
                self.sudo().write({
                    "cash_handover_expected_cash": expected_cash,
                    "cash_handover_expected_cash_set": True,
                })
        return result

    @api.model_create_multi
    def create(self, vals_list):
        snapshot_fields = {
            "cash_handover_expected_cash",
            "cash_handover_expected_cash_set",
        }
        if not self.env.su and any(
            snapshot_fields.intersection(vals) for vals in vals_list
        ):
            raise AccessError("POS cash handover snapshots are system-managed.")
        return super().create(vals_list)

    def write(self, vals):
        snapshot_fields = {
            "cash_handover_expected_cash",
            "cash_handover_expected_cash_set",
        }
        if not self.env.su and snapshot_fields.intersection(vals):
            raise AccessError("POS cash handover snapshots are system-managed.")
        return super().write(vals)

    @api.model
    def action_open_handover_eligible_sessions(self):
        user = self.env.user
        is_admin = self.env.su or user.has_group("base.group_system")
        is_manager = user.has_group("point_of_sale.group_pos_manager")
        if not is_admin and not user.has_group("point_of_sale.group_pos_user"):
            raise AccessError("Chỉ người dùng POS mới được xem phiên bàn giao.")

        domain = [
            ("state", "=", "closed"),
            ("bank_statement_id", "!=", False),
            ("payment_method_ids.type", "=", "cash"),
            ("payment_method_ids.journal_id.type", "=", "cash"),
        ]
        if not (is_manager or is_admin):
            domain.append(("user_id", "=", user.id))

        candidates = self.search(domain, order="stop_at desc, id desc")
        handed_over_session_ids = set(
            self.env["pos.cash.handover"]
            .sudo()
            .search([("pos_session_id", "in", candidates.ids)])
            .mapped("pos_session_id")
            .ids
        )
        eligible_ids = [
            session.id
            for session in candidates
            if session.id not in handed_over_session_ids
            and session._get_cash_handover_expected()[0]
        ]
        if not eligible_ids:
            return {
                "type": "ir.actions.client",
                "tag": "display_notification",
                "params": {
                    "title": "Bàn giao ca",
                    "message": (
                        "Không có phiên POS đủ điều kiện. Hãy kiểm tra phiên đã "
                        "đóng và quầy chỉ có một phương thức tiền mặt."
                        if not (is_manager or is_admin)
                        else "Không có phiên POS nào đang chờ bàn giao. Hãy kiểm "
                        "tra cấu hình cash của quầy nếu cần."
                    ),
                    "type": "info",
                    "sticky": False,
                },
            }
        return {
            "type": "ir.actions.act_window",
            "name": "Phiên POS đủ điều kiện bàn giao",
            "res_model": "pos.session",
            "view_mode": "list",
            "views": [(
                self.env.ref(
                    "pos_cash_handover.view_pos_cash_handover_session_list"
                ).id,
                "list",
            )],
            "search_view_id": self.env.ref(
                "pos_cash_handover.view_pos_cash_handover_session_search"
            ).id,
            "domain": [("id", "in", eligible_ids)],
            "target": "current",
        }

    @api.model
    def action_open_cashier_handover_center(self):
        user = self.env.user
        if not (
            self.env.su
            or user.has_group("base.group_system")
            or user.has_group("point_of_sale.group_pos_user")
        ):
            raise AccessError("Chỉ thu ngân hoặc quản trị viên mới truy cập được.")
        return self.action_open_handover_eligible_sessions()

    def action_open_cash_handover(self):
        self.ensure_one()
        user = self.env.user
        is_admin = self.env.su or user.has_group("base.group_system")
        is_manager = user.has_group("point_of_sale.group_pos_manager")
        handover = self.cash_handover_ids[:1]
        if not is_admin and not is_manager and self.user_id != user:
            raise AccessError("Bạn chỉ được thao tác phiếu của phiên do mình mở.")
        if handover:
            return {
                "type": "ir.actions.act_window",
                "name": "Phiếu bàn giao",
                "res_model": "pos.cash.handover",
                "view_mode": "form",
                "res_id": handover.id,
                "target": "current",
            }
        if is_manager and not is_admin:
            raise AccessError("Quản lý chỉ được xem phiếu bàn giao đã tạo.")
        if self.state != "closed":
            raise UserError(
                "Phiên POS chưa đóng. Hãy hoàn tất đóng phiên trước khi tạo bàn giao ca."
            )
        return self.action_create_cash_handover()

    def action_create_cash_handover(self):
        self.ensure_one()
        user = self.env.user
        is_admin = self.env.su or user.has_group("base.group_system")
        if not is_admin and (
            not user.has_group("point_of_sale.group_pos_user")
            or user.has_group("point_of_sale.group_pos_manager")
        ):
            raise AccessError("Chỉ thu ngân mới được tạo phiếu bàn giao.")
        self.check_access("read")
        if not is_admin and self.user_id != user:
            raise AccessError("Bạn chỉ được tạo phiếu cho phiên POS do mình mở.")
        if self.env["pos.cash.handover"].sudo().search_count(
            [("pos_session_id", "=", self.id)]
        ):
            raise UserError("Phiên POS này đã có phiếu bàn giao.")
        is_valid, cash_details = self._get_cash_handover_reconciliation()
        if not is_valid:
            raise ValidationError(
                "Phiên POS không có dữ liệu đối soát tiền mặt hợp lệ. "
                "Cần phiên đã đóng, Cash method/journal hợp lệ và số tiền "
                "đóng phiên do Odoo cung cấp."
            )
        return {
            "type": "ir.actions.act_window",
            "name": "Tạo phiếu bàn giao",
            "res_model": "pos.cash.handover",
            "view_mode": "form",
            "views": [(
                self.env.ref(
                    "pos_cash_handover.view_pos_cash_handover_form"
                ).id,
                "form",
            )],
            "target": "current",
            "context": {
                "default_pos_session_id": self.id,
                "default_opening_cash": cash_details.get("opening", 0.0),
                "default_cash_sales": cash_details.get("payment_amount", 0.0),
                "default_expected_cash": cash_details["amount"],
            },
        }


class PosCashHandover(models.Model):
    _name = "pos.cash.handover"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "POS Cash Handover"
    _order = "handover_date desc, id desc"
    _mail_post_access = "read"

    name = fields.Char(
        string="Mã phiếu",
        required=True,
        readonly=True,
        copy=False,
        default="/",
    )
    pos_session_id = fields.Many2one(
        "pos.session",
        string="Phiên POS",
        required=True,
        index=True,
        ondelete="restrict",
        domain="[('state', '=', 'closed')]",
    )
    cashier_id = fields.Many2one(
        "res.users",
        string="Thu ngân",
        related="pos_session_id.user_id",
        store=True,
        readonly=True,
        index=True,
    )
    session_closed_at = fields.Datetime(
        string="Ngày đóng phiên",
        related="pos_session_id.stop_at",
        store=True,
        readonly=True,
    )
    company_id = fields.Many2one(
        "res.company",
        related="pos_session_id.company_id",
        store=True,
        readonly=True,
        index=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        related="pos_session_id.currency_id",
        readonly=True,
    )
    expected_cash = fields.Monetary(
        string="Tiền dự kiến",
        required=True,
        readonly=True,
        currency_field="currency_id",
        copy=False,
        tracking=True,
    )
    opening_cash = fields.Monetary(
        string="Tiền mặt đầu ca",
        readonly=True,
        currency_field="currency_id",
        copy=False,
    )
    cash_sales = fields.Monetary(
        string="Doanh thu tiền mặt",
        readonly=True,
        currency_field="currency_id",
        copy=False,
    )
    counted_cash = fields.Monetary(
        string="Tiền thực đếm",
        required=True,
        currency_field="currency_id",
        tracking=True,
    )
    note = fields.Text(string="Ghi chú", tracking=True)
    difference = fields.Monetary(
        string="Chênh lệch",
        compute="_compute_difference",
        store=True,
        currency_field="currency_id",
        tracking=True,
    )
    state = fields.Selection(
        [
            ("draft", "Nháp"),
            ("submitted", "Đã gửi"),
            ("confirmed", "Đã xác nhận"),
        ],
        string="Trạng thái",
        required=True,
        default="draft",
        copy=False,
        index=True,
        tracking=True,
    )
    handover_date = fields.Date(
        string="Ngày bàn giao",
        required=True,
        default=fields.Date.context_today,
    )
    submitted_by = fields.Many2one(
        "res.users",
        string="Người gửi",
        readonly=True,
        copy=False,
    )
    submitted_at = fields.Datetime(
        string="Thời gian gửi",
        readonly=True,
        copy=False,
    )
    confirmed_by = fields.Many2one(
        "res.users",
        string="Người xác nhận",
        readonly=True,
        copy=False,
    )
    confirmed_at = fields.Datetime(
        string="Thời gian xác nhận",
        readonly=True,
        copy=False,
    )
    rejected_by = fields.Many2one(
        "res.users",
        string="Người trả về",
        readonly=True,
        copy=False,
    )
    rejected_at = fields.Datetime(
        string="Thời gian trả về",
        readonly=True,
        copy=False,
    )
    reject_reason = fields.Text(
        string="Lý do trả về",
        readonly=True,
        copy=False,
        tracking=True,
    )

    _pos_session_unique = models.Constraint(
        "UNIQUE(pos_session_id)",
        "Mỗi phiên POS chỉ được có một phiếu bàn giao.",
    )
    _counted_cash_nonnegative = models.Constraint(
        "CHECK(counted_cash >= 0)",
        "Tiền thực đếm không được âm.",
    )

    @api.depends("counted_cash", "expected_cash")
    def _compute_difference(self):
        for handover in self:
            handover.difference = handover.counted_cash - handover.expected_cash

    def _check_pos_session(self, session):
        session.ensure_one()
        if session.state != "closed":
            raise ValidationError("Chỉ có thể bàn giao cho phiên POS đã đóng.")
        if not session.payment_method_ids.filtered(
            lambda method: method.type == "cash"
        ):
            raise ValidationError(
                "Phiên POS chưa cấu hình phương thức thanh toán tiền mặt."
            )
        if not session.user_id:
            raise ValidationError("Phiên POS chưa xác định được thu ngân.")
        is_valid, cash_details = session._get_cash_handover_reconciliation()
        if not is_valid:
            raise ValidationError(
                "Phiên POS chưa có dữ liệu đối soát tiền mặt hợp lệ. "
                "Kiểm tra Cash journal, phiếu thu/chi và dữ liệu đóng phiên."
            )
        return cash_details

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access("create")
        user = self.env.user
        is_admin = self.env.su or user.has_group("base.group_system")
        if not is_admin and (
            not user.has_group("point_of_sale.group_pos_user")
            or user.has_group("point_of_sale.group_pos_manager")
        ):
            raise AccessError("Bạn không có quyền tạo phiếu bàn giao POS.")

        prepared_vals = []
        seen_sessions = set()
        for incoming_vals in vals_list:
            vals = dict(incoming_vals)
            if vals.get("state", "draft") != "draft":
                raise ValidationError("Phiếu bàn giao mới phải ở trạng thái Nháp.")
            if any(
                vals.get(field)
                for field in (
                    "submitted_by",
                    "submitted_at",
                    "confirmed_by",
                    "confirmed_at",
                    "rejected_by",
                    "rejected_at",
                    "reject_reason",
                )
            ):
                raise ValidationError("Thông tin gửi và xác nhận được hệ thống tự ghi.")

            session_id = vals.get("pos_session_id") or self.env.context.get(
                "default_pos_session_id"
            )
            if session_id and not vals.get("pos_session_id"):
                vals["pos_session_id"] = session_id
            session = self.env["pos.session"].browse(session_id).exists()
            if not session:
                raise ValidationError("Hãy chọn một phiên POS hợp lệ.")
            session.check_access("read")
            cash_details = self._check_pos_session(session)
            if not is_admin and session.user_id != user:
                raise AccessError("Bạn chỉ được tạo phiếu cho phiên POS của mình.")
            if vals.get("counted_cash", 0) < 0:
                raise ValidationError("Tiền thực đếm không được âm.")
            if session.id in seen_sessions or self.sudo().search_count(
                [("pos_session_id", "=", session.id)]
            ):
                raise ValidationError(
                    "Phiên POS này đã có phiếu bàn giao; không thể tạo phiếu trùng."
                )
            seen_sessions.add(session.id)

            vals.update(
                {
                    "name": self.env["ir.sequence"].next_by_code(
                        "pos.cash.handover"
                    ),
                    "expected_cash": cash_details["amount"],
                    "opening_cash": cash_details.get("opening", 0.0),
                    "cash_sales": cash_details.get("payment_amount", 0.0),
                    "state": "draft",
                    "handover_date": fields.Date.context_today(self),
                }
            )
            prepared_vals.append(vals)
        return super().create(prepared_vals)

    def write(self, vals):
        self.check_access("write")
        user = self.env.user
        is_admin = self.env.su or user.has_group("base.group_system")
        if not is_admin and user.has_group("point_of_sale.group_pos_manager"):
            raise AccessError("Quản lý chỉ được xác nhận phiếu đã gửi.")
        if any(handover.state != "draft" for handover in self):
            raise UserError("Chỉ được chỉnh sửa phiếu đang ở trạng thái Nháp.")
        protected_fields = {
            "name",
            "expected_cash",
            "opening_cash",
            "cash_sales",
            "state",
            "submitted_by",
            "submitted_at",
            "confirmed_by",
            "confirmed_at",
            "rejected_by",
            "rejected_at",
            "reject_reason",
        }
        if protected_fields.intersection(vals):
            raise UserError("Trường hệ thống chỉ được cập nhật qua thao tác quy trình.")
        if "pos_session_id" in vals:
            raise UserError("Không thể đổi phiên POS sau khi tạo phiếu.")
        if not is_admin and any(
            handover.cashier_id != user for handover in self
        ):
            raise AccessError("Bạn chỉ được sửa phiếu Nháp của chính mình.")
        if not is_admin and set(vals) - {"counted_cash", "note"}:
            raise UserError(
                "Thu ngân chỉ được cập nhật tiền thực đếm và ghi chú khi phiếu còn Nháp."
            )
        if vals.get("counted_cash", 0) < 0:
            raise ValidationError("Tiền thực đếm không được âm.")
        return super().write(vals)

    def unlink(self):
        self.check_access("unlink")
        user = self.env.user
        is_admin = self.env.su or user.has_group("base.group_system")
        if not is_admin and user.has_group("point_of_sale.group_pos_manager"):
            raise AccessError("Quản lý không được xóa phiếu bàn giao.")
        if any(handover.state != "draft" for handover in self):
            raise UserError("Không thể xóa phiếu đã gửi hoặc đã xác nhận.")
        if not is_admin and any(
            handover.cashier_id != user for handover in self
        ):
            raise AccessError("Bạn chỉ được xóa phiếu Nháp của chính mình.")
        return super().unlink()

    @api.onchange("pos_session_id")
    def _onchange_pos_session_id(self):
        if self.pos_session_id:
            is_valid, cash_details = (
                self.pos_session_id._get_cash_handover_reconciliation()
            )
            if is_valid:
                self.opening_cash = cash_details.get("opening", 0.0)
                self.cash_sales = cash_details.get("payment_amount", 0.0)
                self.expected_cash = cash_details["amount"]

    def action_submit(self):
        self.check_access("write")
        user = self.env.user
        is_admin = self.env.su or user.has_group("base.group_system")
        if not is_admin and (
            not user.has_group("point_of_sale.group_pos_user")
            or user.has_group("point_of_sale.group_pos_manager")
        ):
            raise AccessError("Chỉ thu ngân POS mới được gửi phiếu bàn giao.")
        if any(handover.state != "draft" for handover in self):
            raise UserError("Chỉ có thể gửi phiếu đang ở trạng thái Nháp.")
        if not is_admin and any(handover.cashier_id != user for handover in self):
            raise AccessError("Bạn chỉ được gửi phiếu bàn giao của chính mình.")
        return super(PosCashHandover, self).write(
            {
                "state": "submitted",
                "submitted_by": self.env.user.id,
                "submitted_at": fields.Datetime.now(),
                "rejected_by": False,
                "rejected_at": False,
                "reject_reason": False,
            }
        )

    def action_open_reject_wizard(self):
        self.ensure_one()
        user = self.env.user
        is_admin = self.env.su or user.has_group("base.group_system")
        if not is_admin and not user.has_group(
            "point_of_sale.group_pos_manager"
        ):
            raise AccessError("Chỉ Quản lý POS mới được trả phiếu về nháp.")
        if self.state != "submitted":
            raise UserError(
                "Chỉ có thể trả về nháp đối với phiếu đang ở trạng thái Đã gửi."
            )
        return {
            "type": "ir.actions.act_window",
            "name": "Trả phiếu bàn giao về nháp",
            "res_model": "pos.cash.handover.reject.wizard",
            "view_mode": "form",
            "views": [
                (
                    self.env.ref(
                        "pos_cash_handover.view_pos_cash_handover_reject_wizard_form"
                    ).id,
                    "form",
                )
            ],
            "target": "new",
            "context": {"default_handover_id": self.id},
        }

    def action_reject(self, reason=None):
        self.check_access("write")
        user = self.env.user
        is_admin = self.env.su or user.has_group("base.group_system")
        if not is_admin and not user.has_group(
            "point_of_sale.group_pos_manager"
        ):
            raise AccessError("Chỉ Quản lý POS mới được trả phiếu về nháp.")
        if any(handover.state != "submitted" for handover in self):
            raise UserError(
                "Chỉ có thể trả về nháp đối với phiếu đang ở trạng thái Đã gửi."
            )
        clean_reason = (reason or "").strip()
        if not clean_reason:
            raise ValidationError("Vui lòng nhập lý do trả phiếu về nháp.")
        result = super(PosCashHandover, self).write(
            {
                "state": "draft",
                "rejected_by": self.env.user.id,
                "rejected_at": fields.Datetime.now(),
                "reject_reason": clean_reason,
            }
        )
        for handover in self:
            handover.message_post(
                body=f"Quản lý đã trả phiếu về Nháp. Lý do: {clean_reason}",
                subtype_xmlid="mail.mt_note",
            )
        return result

    def action_print_handover(self):
        self.ensure_one()
        return self.env.ref(
            "pos_cash_handover.action_report_pos_cash_handover"
        ).report_action(self)

    def action_confirm(self):
        self.check_access("write")
        user = self.env.user
        is_admin = self.env.su or user.has_group("base.group_system")
        if not is_admin and not user.has_group(
            "point_of_sale.group_pos_manager"
        ):
            raise AccessError("Chỉ Quản lý POS mới được xác nhận phiếu bàn giao.")
        if any(handover.state != "submitted" for handover in self):
            raise UserError("Chỉ có thể xác nhận phiếu đã gửi.")
        return super(PosCashHandover, self).write(
            {
                "state": "confirmed",
                "confirmed_by": self.env.user.id,
                "confirmed_at": fields.Datetime.now(),
            }
        )
