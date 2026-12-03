from odoo import fields, models


class PosCashHandoverRejectWizard(models.TransientModel):
    _name = "pos.cash.handover.reject.wizard"
    _description = "Trả phiếu bàn giao tiền mặt về nháp"

    handover_id = fields.Many2one(
        "pos.cash.handover",
        string="Phiếu bàn giao",
        required=True,
        readonly=True,
    )
    reason = fields.Text(
        string="Lý do trả về",
        required=True,
    )

    def action_confirm_reject(self):
        self.ensure_one()
        self.handover_id.action_reject(reason=self.reason)
        return {"type": "ir.actions.act_window_close"}
