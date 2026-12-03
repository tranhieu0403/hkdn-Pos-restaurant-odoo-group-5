from datetime import datetime, time, timedelta

import pytz

from odoo import api, fields, models, _
from odoo.exceptions import AccessError


PERIOD_CONFIG = {
    "today": ("Hôm nay", 1),
    "7d": ("7 ngày gần nhất", 7),
    "30d": ("30 ngày gần nhất", 30),
}


class RestaurantDashboard(models.AbstractModel):
    _name = "restaurant.management.dashboard"
    _description = "Restaurant management dashboard"

    @api.model
    def get_dashboard_data(self, period="7d"):
        if not (
            self.env.user.has_group(
                "restaurant_management.group_restaurant_manager"
            )
            or self.env.user.has_group("base.group_system")
        ):
            raise AccessError(_("Only restaurant managers can open this dashboard."))

        if period not in PERIOD_CONFIG:
            period = "7d"
        period_label, period_days = PERIOD_CONFIG[period]

        company = self.env.company
        currency = company.currency_id
        timezone = pytz.timezone(
            self.env.context.get("tz") or self.env.user.tz or "UTC"
        )
        today = fields.Date.context_today(self)
        first_day = today - timedelta(days=period_days - 1)
        period_start_utc = timezone.localize(
            datetime.combine(first_day, time.min)
        ).astimezone(pytz.UTC).replace(tzinfo=None)
        today_start_utc = timezone.localize(
            datetime.combine(today, time.min)
        ).astimezone(pytz.UTC).replace(tzinfo=None)
        end_utc = timezone.localize(
            datetime.combine(today + timedelta(days=1), time.min)
        ).astimezone(pytz.UTC).replace(tzinfo=None)

        order_model = self.env["pos.order"].with_company(company)
        paid_domain = [
            ("company_id", "=", company.id),
            ("state", "in", ["paid", "done", "invoiced"]),
        ]
        today_paid_domain = paid_domain + [
            ("date_order", ">=", today_start_utc),
            ("date_order", "<", end_utc),
        ]
        period_paid_domain = paid_domain + [
            ("date_order", ">=", period_start_utc),
            ("date_order", "<", end_utc),
        ]

        today_totals = order_model._read_group(
            today_paid_domain,
            [],
            ["amount_total:sum", "__count"],
        )
        today_revenue = currency.round(
            (today_totals[0][0] or 0.0) if today_totals else 0.0
        )
        paid_order_count = int(
            (today_totals[0][1] or 0) if today_totals else 0
        )

        if period == "today":
            hourly_revenue = {hour: 0.0 for hour in range(24)}
            today_orders = order_model.search_read(
                today_paid_domain,
                ["date_order", "amount_total"],
            )
            for order in today_orders:
                local_dt = fields.Datetime.context_timestamp(
                    self.with_context(tz=timezone.zone), order["date_order"]
                )
                hourly_revenue[local_dt.hour] += order["amount_total"] or 0.0
            chart_labels = [f"{hour:02d}h" for hour in range(24)]
            chart_values = [
                currency.round(hourly_revenue[hour]) for hour in range(24)
            ]
            period_revenue = today_revenue
            period_order_count = paid_order_count
        else:
            chart_groups = order_model.with_context(tz=timezone.zone)._read_group(
                period_paid_domain,
                ["date_order:day"],
                ["amount_total:sum", "__count"],
            )
            daily_revenue = {
                fields.Date.to_date(day): currency.round(amount or 0.0)
                for day, amount, _count in chart_groups
            }
            chart_days = [
                first_day + timedelta(days=offset)
                for offset in range(period_days)
            ]
            chart_labels = [day.strftime("%d/%m") for day in chart_days]
            chart_values = [
                daily_revenue.get(day, 0.0) for day in chart_days
            ]
            period_revenue = currency.round(sum(chart_values))
            period_order_count = sum(
                int(count or 0) for _day, _amount, count in chart_groups
            )

        dish_count = self.env["product.template"].with_company(company).search_count([
            ("is_restaurant_dish", "=", True),
            ("active", "=", True),
            ("company_id", "in", [False, company.id]),
        ])
        open_session_domain = [
            ("company_id", "=", company.id),
            ("state", "in", ["opening_control", "opened", "closing_control"]),
        ]
        open_sessions = self.env["pos.session"].with_company(company).search(
            open_session_domain
        )
        open_session_count = len(open_sessions)
        working_employee_count = len(open_sessions.mapped("user_id"))
        serving_table_orders = order_model.search([
            ("company_id", "=", company.id),
            ("state", "=", "draft"),
            ("table_id", "!=", False),
        ])
        serving_table_count = len(serving_table_orders.mapped("table_id"))
        pos_session_count = self.env["pos.session"].with_company(company).search_count([
            ("company_id", "=", company.id),
            ("start_at", ">=", today_start_utc),
            ("start_at", "<", end_utc),
        ])
        pending_handover_count = self.env["pos.cash.handover"].with_company(company).search_count([
            ("company_id", "=", company.id),
            ("state", "=", "submitted"),
        ])
        cash_payment_totals = self.env["pos.payment"].with_company(company)._read_group(
            [
                ("company_id", "=", company.id),
                ("payment_method_id.type", "=", "cash"),
                ("pos_order_id.state", "in", ["paid", "done", "invoiced"]),
                ("pos_order_id.date_order", ">=", today_start_utc),
                ("pos_order_id.date_order", "<", end_utc),
            ],
            [],
            ["amount:sum"],
        )
        cash_paid_today = currency.round(
            (cash_payment_totals[0][0] or 0.0) if cash_payment_totals else 0.0
        )
        handover_model = self.env["pos.cash.handover"].with_company(company)
        today_handover_domain = [
            ("company_id", "=", company.id),
            ("handover_date", "=", today),
            ("state", "in", ["submitted", "confirmed"]),
        ]
        shortage_totals = handover_model._read_group(
            today_handover_domain + [("difference", "<", 0)],
            [],
            ["difference:sum"],
        )
        surplus_totals = handover_model._read_group(
            today_handover_domain + [("difference", ">", 0)],
            [],
            ["difference:sum"],
        )
        cash_shortage_today = currency.round(
            abs(shortage_totals[0][0] or 0.0) if shortage_totals else 0.0
        )
        cash_surplus_today = currency.round(
            (surplus_totals[0][0] or 0.0) if surplus_totals else 0.0
        )

        line_groups = self.env["pos.order.line"].with_company(company)._read_group(
            [
                ("order_id.company_id", "=", company.id),
                ("order_id.state", "in", ["paid", "done", "invoiced"]),
                ("order_id.date_order", ">=", period_start_utc),
                ("order_id.date_order", "<", end_utc),
                ("product_id", "!=", False),
                ("qty", ">", 0),
            ],
            ["product_id"],
            ["qty:sum", "price_subtotal_incl:sum"],
        )
        ranked_dishes = sorted(
            [
                (product, qty or 0.0, revenue or 0.0)
                for product, qty, revenue in line_groups
                if product and (qty or 0.0) > 0
            ],
            key=lambda item: (-item[1], -item[2], item[0].id),
        )[:5]
        max_qty = ranked_dishes[0][1] if ranked_dishes else 0.0
        top_dishes = [
            {
                "rank": idx,
                "product_id": product.id,
                "name": product.name,
                "code": (
                    product.product_tmpl_id.restaurant_code
                    or product.default_code
                    or ""
                ),
                "qty": int(qty) if float(qty).is_integer() else round(qty, 2),
                "revenue": currency.format(currency.round(revenue)),
                "share_pct": round((qty / max_qty) * 100) if max_qty else 0,
            }
            for idx, (product, qty, revenue) in enumerate(ranked_dishes, start=1)
        ]

        recent_orders = order_model.search_read(
            paid_domain,
            ["name", "date_order", "user_id", "amount_total", "state"],
            order="date_order desc, id desc",
            limit=8,
        )

        return {
            "today_label": today.strftime("%d/%m/%Y"),
            "period": period,
            "period_label": period_label,
            "period_revenue": currency.format(period_revenue),
            "period_order_count": period_order_count,
            "currency_symbol": currency.symbol,
            "today_revenue": currency.format(today_revenue),
            "paid_order_count": paid_order_count,
            "serving_table_count": serving_table_count,
            "working_employee_count": working_employee_count,
            "active_dish_count": dish_count,
            "open_session_count": open_session_count,
            "pos_session_count": pos_session_count,
            "pending_handover_count": pending_handover_count,
            "cash_paid_today": currency.format(cash_paid_today),
            "cash_shortage_today": currency.format(cash_shortage_today),
            "cash_surplus_today": currency.format(cash_surplus_today),
            "chart_labels": chart_labels,
            "chart_values": chart_values,
            "top_dishes": top_dishes,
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
