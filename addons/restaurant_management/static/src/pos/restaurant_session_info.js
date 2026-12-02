import { Navbar } from "@point_of_sale/app/components/navbar/navbar";
import { patch } from "@web/core/utils/patch";

patch(Navbar.prototype, {
    get restaurantSessionStartTime() {
        const startAt = this.pos.session?.start_at;
        if (!startAt) {
            return "";
        }
        const start = luxon.DateTime.fromSQL(startAt, { zone: "utc" });
        return start.isValid ? start.toLocal().toFormat("HH:mm") : "";
    },
});
