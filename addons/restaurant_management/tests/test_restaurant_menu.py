from odoo import Command
from odoo.exceptions import ValidationError
from odoo.tests import TransactionCase


class TestRestaurantMenu(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.category = cls.env["pos.category"].create({"name": "Test dishes"})

    def _create_dish(self, code="TEST001", **values):
        vals = {
            "name": "Test dish",
            "is_restaurant_dish": True,
            "restaurant_code": code,
            "pos_categ_ids": [Command.set(self.category.ids)],
            "list_price": 25000,
        }
        vals.update(values)
        return self.env["product.template"].create(vals)

    def test_create_update_and_archive_dish(self):
        dish = self._create_dish(code=" test001 ")
        self.assertEqual(dish.restaurant_code, "TEST001")
        self.assertTrue(dish.is_storable)

        dish.write({"name": "Updated test dish", "list_price": 30000})
        self.assertEqual(dish.name, "Updated test dish")
        self.assertEqual(dish.list_price, 30000)

        dish.write({"active": False})
        self.assertFalse(dish.active)
        self.assertFalse(
            self.env["product.template"].search([("id", "=", dish.id)])
        )
        self.assertEqual(
            self.env["product.template"]
            .with_context(active_test=False)
            .search_count([("id", "=", dish.id)]),
            1,
        )

    def test_reject_duplicate_code_case_insensitively(self):
        self._create_dish(code="TEST002")
        with self.assertRaises(ValidationError):
            self._create_dish(code="test002")

    def test_reject_negative_price(self):
        dish = self._create_dish(code="TEST003")
        with self.assertRaises(ValidationError):
            dish.write({"list_price": -1})

    def test_require_code_and_category(self):
        with self.assertRaises(ValidationError):
            self._create_dish(code=False)
        with self.assertRaises(ValidationError):
            self._create_dish(code="TEST005", name="   ")
        with self.assertRaises(ValidationError):
            self._create_dish(
                code="TEST004",
                pos_categ_ids=[Command.clear()],
            )
