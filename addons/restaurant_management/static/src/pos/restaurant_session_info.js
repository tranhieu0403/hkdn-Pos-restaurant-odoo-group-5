import { Navbar } from "@point_of_sale/app/components/navbar/navbar";
import { patch } from "@web/core/utils/patch";

patch(Navbar.prototype, {
    async openCashHandover() {
        try {
            const action = await this.pos.data.call(
                "pos.session",
                "action_open_cashier_handover_center",
                []
            );
            if (
                action?.type === "ir.actions.client" &&
                action.tag === "display_notification"
            ) {
                this.notification.add(action.params?.message || "", {
                    title: action.params?.title || "Bàn giao ca",
                    type: action.params?.type || "info",
                    sticky: Boolean(action.params?.sticky),
                });
                return;
            }
            window.location =
                "/odoo/action-pos_cash_handover.action_pos_cash_handover_cashier";
        } catch (error) {
            this.notification.add(
                error?.data?.message ||
                    error?.message ||
                    "Không thể mở màn hình bàn giao ca.",
                { type: "danger" }
            );
        }
    },
    get restaurantSessionStartTime() {
        const startAt = this.pos.session?.start_at;
        if (!startAt) {
            return "";
        }
        const start =
            typeof startAt === "string"
                ? luxon.DateTime.fromSQL(startAt, { zone: "utc" })
                : startAt;
        return start?.isValid ? start.toLocal().toFormat("HH:mm") : "";
    },
});
