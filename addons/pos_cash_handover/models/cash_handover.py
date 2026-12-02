from odoo import api, fields, models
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

    def _get_cash_handover_expected(self):
        closing_data = self.get_closing_control_data()
        cash_details = closing_data.get("default_cash_details")
        if cash_details and cash_details.get("amount") is not None:
            return True, cash_details["amount"]
        if not self.payment_method_ids.filtered(
            lambda method: method.type == "cash"
        ):
            return True, 0.0
        return False, 0.0

    def close_session_from_ui(self, payment_method_closing={}):
        self.ensure_one()
        has_expected_cash, expected_cash = self._get_cash_handover_expected()
        result = super().close_session_from_ui(payment_method_closing)
        if (
            result.get("status")
            and self.state == "closed"
            and has_expected_cash
        ):
            self.sudo().write(
                {
                    "cash_handover_expected_cash": expected_cash,
                    "cash_handover_expected_cash_set": True,
                }
            )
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


class PosCashHandover(models.Model):
    _name = "pos.cash.handover"
    _description = "POS Cash Handover"
    _order = "handover_date desc, id desc"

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
    )
    counted_cash = fields.Monetary(
        string="Tiền thực đếm",
        required=True,
        currency_field="currency_id",
    )
    difference = fields.Monetary(
        string="Chênh lệch",
        compute="_compute_difference",
        store=True,
        currency_field="currency_id",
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
        if not session.cash_handover_expected_cash_set:
            raise ValidationError(
                "Phiên POS chưa có số tiền mặt dự kiến hợp lệ. Chỉ có thể bàn giao phiên đã đóng sau khi cấu hình đối soát tiền mặt POS."
            )
        if not session.user_id:
            raise ValidationError("Phiên POS chưa xác định được thu ngân.")

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access("create")
        if not self.env.user.has_group("point_of_sale.group_pos_user"):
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
                )
            ):
                raise ValidationError("Thông tin gửi và xác nhận được hệ thống tự ghi.")

            session = self.env["pos.session"].browse(
                vals.get("pos_session_id")
            ).exists()
            if not session:
                raise ValidationError("Hãy chọn một phiên POS hợp lệ.")
            session.check_access("read")
            self._check_pos_session(session)
            if session.user_id != self.env.user:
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
                    "expected_cash": session.cash_handover_expected_cash,
                    "state": "draft",
                }
            )
            prepared_vals.append(vals)
        return super().create(prepared_vals)

    def write(self, vals):
        self.check_access("write")
        if any(handover.state != "draft" for handover in self):
            raise UserError("Chỉ được chỉnh sửa phiếu đang ở trạng thái Nháp.")
        protected_fields = {
            "name",
            "expected_cash",
            "state",
            "submitted_by",
            "submitted_at",
            "confirmed_by",
            "confirmed_at",
        }
        if protected_fields.intersection(vals):
            raise UserError("Trường hệ thống chỉ được cập nhật qua thao tác quy trình.")
        if "pos_session_id" in vals:
            raise UserError("Không thể đổi phiên POS sau khi tạo phiếu.")
        if vals.get("counted_cash", 0) < 0:
            raise ValidationError("Tiền thực đếm không được âm.")
        return super().write(vals)

    def unlink(self):
        self.check_access("unlink")
        if any(handover.state != "draft" for handover in self):
            raise UserError("Không thể xóa phiếu đã gửi hoặc đã xác nhận.")
        return super().unlink()

    def action_submit(self):
        self.check_access("write")
        if not self.env.user.has_group("point_of_sale.group_pos_user"):
            raise AccessError("Chỉ thu ngân POS mới được gửi phiếu bàn giao.")
        if any(handover.state != "draft" for handover in self):
            raise UserError("Chỉ có thể gửi phiếu đang ở trạng thái Nháp.")
        if any(handover.cashier_id != self.env.user for handover in self):
            raise AccessError("Bạn chỉ được gửi phiếu bàn giao của chính mình.")
        return super(PosCashHandover, self).write(
            {
                "state": "submitted",
                "submitted_by": self.env.user.id,
                "submitted_at": fields.Datetime.now(),
            }
        )

    def action_confirm(self):
        self.check_access("write")
        if not self.env.user.has_group("point_of_sale.group_pos_manager"):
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
