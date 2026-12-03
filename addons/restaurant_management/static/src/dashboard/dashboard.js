/** @odoo-module **/

import { Component, onWillStart, proxy } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { useService } from "@web/core/utils/hooks";
import { useChart } from "@web/core/utils/chart_hook";

export class RestaurantDashboard extends Component {
    static template = "restaurant_management.Dashboard";

    setup() {
        this.orm = useService("orm");
        this.action = useService("action");
        this.state = proxy({
            loading: true,
            error: null,
            data: null,
            period: "7d",
        });
        this.chart = useChart(() => this.getChartConfig());
        onWillStart(() => this.loadDashboard());
    }

    async loadDashboard(period = this.state.period) {
        this.state.loading = true;
        this.state.error = null;
        this.state.period = period;
        try {
            this.state.data = await this.orm.call(
                "restaurant.management.dashboard",
                "get_dashboard_data",
                [period]
            );
        } catch (error) {
            this.state.error = error.message || "Không thể tải dữ liệu tổng quan.";
            console.error("Restaurant dashboard failed to load", error);
        } finally {
            this.state.loading = false;
        }
    }

    setPeriod(period) {
        if (this.state.loading || this.state.period === period) {
            return;
        }
        return this.loadDashboard(period);
    }

    getChartConfig() {
        const data = this.state.data || {
            chart_labels: [],
            chart_values: [],
            currency_symbol: "",
            period: this.state.period,
        };
        const numberFormat = new Intl.NumberFormat("vi-VN", {
            maximumFractionDigits: 0,
        });
        const isToday = data.period === "today";
        return {
            type: isToday ? "bar" : "line",
            data: {
                labels: data.chart_labels,
                datasets: [
                    {
                        label: "Doanh thu",
                        data: data.chart_values,
                        borderColor: "#714B67",
                        backgroundColor: isToday
                            ? "rgba(113, 75, 103, 0.72)"
                            : "rgba(113, 75, 103, 0.14)",
                        pointBackgroundColor: "#714B67",
                        pointRadius: data.period === "30d" ? 2 : 3,
                        pointHoverRadius: 5,
                        borderWidth: isToday ? 1 : 3,
                        borderRadius: isToday ? 4 : 0,
                        fill: !isToday,
                        tension: 0.3,
                    },
                ],
            },
            options: {
                maintainAspectRatio: false,
                responsive: true,
                plugins: {
                    legend: { display: false },
                    tooltip: {
                        callbacks: {
                            label: (context) =>
                                `${numberFormat.format(context.parsed.y)} ${data.currency_symbol}`,
                        },
                    },
                },
                scales: {
                    x: {
                        grid: { display: false },
                    },
                    y: {
                        beginAtZero: true,
                        ticks: {
                            callback: (value) => numberFormat.format(value),
                        },
                    },
                },
            },
        };
    }

    openAction(xmlid) {
        return this.action.doAction(xmlid);
    }

    openOrder(orderId) {
        return this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "pos.order",
            res_id: orderId,
            views: [[false, "form"]],
            target: "current",
        });
    }

    openPos() {
        return this.openAction("point_of_sale.action_client_pos_menu");
    }
}

registry.category("actions").add("restaurant_management.dashboard", RestaurantDashboard);
