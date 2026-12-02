import { Navbar } from "@point_of_sale/app/components/navbar/navbar";
import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";

patch(Navbar.prototype, {
    setup() {
        super.setup();
        this.restaurantAction = useService("action");
    },
    openCashHandover() {
        return this.restaurantAction.doAction(
            "pos_cash_handover.action_pos_cash_handover_cashier"
        );
    },
    get restaurantSessionStartTime() {
        const startAt = this.pos.session?.start_at;
        if (!startAt) {
            return "";
        }
        const start = luxon.DateTime.fromSQL(startAt, { zone: "utc" });
        return start.isValid ? start.toLocal().toFormat("HH:mm") : "";
    },
});
