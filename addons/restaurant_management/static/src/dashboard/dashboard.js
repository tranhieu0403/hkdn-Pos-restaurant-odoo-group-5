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
        this.state = proxy({ loading: true, error: null, data: null });
        this.chart = useChart(() => this.getChartConfig());
        onWillStart(() => this.loadDashboard());
    }

    async loadDashboard() {
        this.state.loading = true;
        this.state.error = null;
        try {
            this.state.data = await this.orm.call(
                "restaurant.management.dashboard",
                "get_dashboard_data",
                []
            );
        } catch (error) {
            this.state.error = error.message || "Không thể tải dữ liệu tổng quan.";
            console.error("Restaurant dashboard failed to load", error);
        } finally {
            this.state.loading = false;
        }
    }

    getChartConfig() {
        const data = this.state.data;
        const numberFormat = new Intl.NumberFormat("vi-VN", {
            maximumFractionDigits: 0,
        });
        return {
            type: "line",
            data: {
                labels: data.chart_labels,
                datasets: [
                    {
                        label: "Doanh thu",
                        data: data.chart_values,
                        borderColor: "#714B67",
                        backgroundColor: "rgba(113, 75, 103, 0.14)",
                        pointBackgroundColor: "#714B67",
                        pointRadius: 3,
                        pointHoverRadius: 5,
                        borderWidth: 3,
                        fill: true,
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

    openPos() {
        return this.openAction("point_of_sale.action_client_pos_menu");
    }
}

registry.category("actions").add("restaurant_management.dashboard", RestaurantDashboard);
