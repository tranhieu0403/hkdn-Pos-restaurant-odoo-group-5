import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";

patch(PaymentScreen.prototype, {
    setup() {
        super.setup(...arguments);
        this.restaurantNotification = useService("notification");
    },

    get configPaymentMethods() {
        const paymentMethods = super.configPaymentMethods;
        if (!this.pos.config.module_pos_restaurant) {
            return paymentMethods;
        }
        return paymentMethods.filter((method) => method.type === "cash");
    },

    get restaurantQuickCashAmounts() {
        return [50000, 100000, 200000, 500000];
    },

    get restaurantTotalDue() {
        return this.currentOrder?.totalDue || 0;
    },

    get restaurantChangeAmount() {
        return Math.abs(this.currentOrder?.change || 0);
    },

    async setRestaurantCashAmount(amount) {
        const cashMethod = this.configPaymentMethods?.find(
            (method) => method.type === "cash"
        );
        if (!cashMethod) {
            this.restaurantNotification.add(
                "Quầy POS chưa cấu hình phương thức thanh toán tiền mặt.",
                { type: "warning" }
            );
            return;
        }

        const cashLine = this.paymentLines.find(
            (line) => line.payment_method_id?.type === "cash"
        );
        if (cashLine) {
            this.selectPaymentLine(cashLine.uuid);
            this.updateSelectedPaymentline(amount);
        } else {
            await this.addNewPaymentLine(cashMethod);
            this.updateSelectedPaymentline(amount);
        }
    },

    async onClickValidate(...args) {
        if (
            this.pos.config.module_pos_restaurant &&
            !this.paymentLines.length &&
            !this.currentOrder.isRefund
        ) {
            const cashMethod = this.configPaymentMethods.find(
                (method) => method.type === "cash"
            );
            if (!cashMethod) {
                this.restaurantNotification.add(
                    "Quầy POS chưa cấu hình phương thức thanh toán tiền mặt.",
                    { type: "danger" }
                );
                return;
            }
            await this.addNewPaymentLine(cashMethod);
            this.updateSelectedPaymentline(this.restaurantTotalDue);
        }
        return super.onClickValidate(...args);
    },
});
