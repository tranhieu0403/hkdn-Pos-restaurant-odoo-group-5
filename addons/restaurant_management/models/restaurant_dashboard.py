from datetime import datetime, time, timedelta

import pytz

from odoo import api, fields, models, _
from odoo.exceptions import AccessError


class RestaurantDashboard(models.AbstractModel):
    _name = "restaurant.management.dashboard"
    _description = "Restaurant management dashboard"

    @api.model
    def get_dashboard_data(self):
        if not (
            self.env.user.has_group(
                "restaurant_management.group_restaurant_manager"
            )
            or self.env.user.has_group("base.group_system")
        ):
            raise AccessError(_("Only restaurant managers can open this dashboard."))

        company = self.env.company
        currency = company.currency_id
        timezone = pytz.timezone(
            self.env.context.get("tz") or self.env.user.tz or "UTC"
        )
        today = fields.Date.context_today(self)
        first_day = today - timedelta(days=6)
        start_utc = timezone.localize(
            datetime.combine(first_day, time.min)
        ).astimezone(pytz.UTC).replace(tzinfo=None)
        end_utc = timezone.localize(
            datetime.combine(today + timedelta(days=1), time.min)
        ).astimezone(pytz.UTC).replace(tzinfo=None)

        order_model = self.env["pos.order"].with_company(company)
        paid_domain = [
            ("company_id", "=", company.id),
            ("state", "in", ["paid", "done", "invoiced"]),
        ]
        chart_groups = order_model.with_context(tz=timezone.zone)._read_group(
            paid_domain
            + [("date_order", ">=", start_utc), ("date_order", "<", end_utc)],
            ["date_order:day"],
            ["amount_total:sum"],
        )
        daily_revenue = {
            fields.Date.to_date(day): currency.round(amount)
            for day, amount in chart_groups
        }
        chart_days = [first_day + timedelta(days=offset) for offset in range(7)]

        today_revenue = daily_revenue.get(today, 0.0)
        paid_order_count = order_model.search_count(paid_domain)

        dish_count = self.env["product.template"].with_company(company).search_count([
            ("is_restaurant_dish", "=", True),
            ("active", "=", True),
            ("company_id", "in", [False, company.id]),
        ])
        open_session_count = self.env["pos.session"].with_company(company).search_count([
            ("company_id", "=", company.id),
            ("state", "in", ["opening_control", "opened", "closing_control"]),
        ])
        recent_orders = order_model.search_read(
            paid_domain,
            ["name", "date_order", "user_id", "amount_total", "state"],
            order="date_order desc, id desc",
            limit=8,
        )

        return {
            "today_label": today.strftime("%d/%m/%Y"),
            "currency_symbol": currency.symbol,
            "today_revenue": currency.format(today_revenue),
            "paid_order_count": paid_order_count,
            "active_dish_count": dish_count,
            "open_session_count": open_session_count,
            "chart_labels": [day.strftime("%d/%m") for day in chart_days],
            "chart_values": [
                daily_revenue.get(day, 0.0) for day in chart_days
            ],
            "recent_orders": [
                {
                    "id": order["id"],
                    "name": order["name"],
                    "date_order": fields.Datetime.context_timestamp(
                        self, order["date_order"]
                    ).strftime("%d/%m/%Y %H:%M"),
                    "cashier": order["user_id"][1] if order["user_id"] else "",
                    "amount": currency.format(order["amount_total"]),
                    "state": order["state"],
                }
                for order in recent_orders
            ],
        }
