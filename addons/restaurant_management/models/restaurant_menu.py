from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ProductTemplate(models.Model):
    _inherit = "product.template"

    is_restaurant_dish = fields.Boolean(
        string="Món ăn nhà hàng",
        default=False,
        copy=False,
    )
    restaurant_code = fields.Char(
        string="Mã món",
        copy=False,
        index=True,
    )

    _restaurant_code_unique = models.Constraint(
        "UNIQUE(restaurant_code)",
        "Mã món phải là duy nhất.",
    )

    @api.model_create_multi
    def create(self, vals_list):
        seen_codes = set()
        for vals in vals_list:
            if vals.get("is_restaurant_dish"):
                vals.setdefault("is_storable", True)
            if vals.get("restaurant_code"):
                vals["restaurant_code"] = vals["restaurant_code"].strip().upper()
            code = vals.get("restaurant_code")
            if code:
                exists = self.sudo().search_count([("restaurant_code", "=", code)])
                if code in seen_codes or exists:
                    raise ValidationError("Mã món phải là duy nhất.")
                seen_codes.add(code)
        return super().create(vals_list)

    def write(self, vals):
        if "restaurant_code" in vals:
            vals = dict(vals)
            code = vals["restaurant_code"]
            vals["restaurant_code"] = code.strip().upper() if code else False
        if "restaurant_code" in vals or vals.get("is_restaurant_dish"):
            seen_codes = set()
            for product in self:
                code = vals.get("restaurant_code", product.restaurant_code)
                is_dish = vals.get("is_restaurant_dish", product.is_restaurant_dish)
                if not is_dish or not code:
                    continue
                exists = self.sudo().search_count([
                    ("restaurant_code", "=", code),
                    ("id", "not in", self.ids),
                ])
                if code in seen_codes or exists:
                    raise ValidationError("Mã món phải là duy nhất.")
                seen_codes.add(code)
        return super().write(vals)

    @api.constrains(
        "is_restaurant_dish",
        "restaurant_code",
        "name",
        "list_price",
        "pos_categ_ids",
    )
    def _check_restaurant_dish(self):
        for product in self.filtered("is_restaurant_dish"):
            if not product.name or not product.name.strip():
                raise ValidationError("Tên món ăn là bắt buộc.")
            if not product.restaurant_code or not product.restaurant_code.strip():
                raise ValidationError("Mã món là bắt buộc.")
            if product.list_price < 0:
                raise ValidationError("Giá bán không được âm.")
            if not product.pos_categ_ids:
                raise ValidationError("Hãy chọn ít nhất một danh mục món ăn.")
