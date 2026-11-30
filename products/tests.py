from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from .models import Product
from .validators import (
    InstrumentPriceValidator,
    validate_instrument_type,
    validate_material,
)


class ProductValidationTests(TestCase):
    def test_instrument_type_validator_has_ukrainian_error_and_code(self):
        with self.assertRaises(ValidationError) as error:
            validate_instrument_type("Невідомий")

        self.assertEqual(error.exception.code, "invalid_instrument_type")
        self.assertIn("тип музичного інструмента", str(error.exception))

    def test_material_validator_rejects_unspecified_material(self):
        with self.assertRaises(ValidationError) as error:
            validate_material("Різне")

        self.assertEqual(error.exception.code, "unspecified_material")
        self.assertIn("Уточніть матеріал", str(error.exception))

    def test_price_validator_is_configurable_and_deconstructible(self):
        validator = InstrumentPriceValidator("10", "5000")

        with self.assertRaises(ValidationError) as error:
            validator(Decimal("5001"))

        self.assertEqual(error.exception.code, "invalid_instrument_price")
        self.assertEqual(validator, InstrumentPriceValidator(10, 5000))
        self.assertNotEqual(validator, InstrumentPriceValidator())
        self.assertEqual(
            validator.deconstruct()[0],
            "products.validators.InstrumentPriceValidator",
        )

    def test_model_clean_requires_wood_for_string_instruments(self):
        product = Product(
            name="Гітара",
            instrument_type="Струнний",
            brand="Yamaha",
            material="Метал",
            price=Decimal("1000.00"),
        )

        with self.assertRaises(ValidationError) as error:
            product.full_clean()

        self.assertEqual(
            error.exception.error_dict["material"][0].code,
            "string_instrument_requires_wood",
        )

    def test_save_does_not_run_full_clean(self):
        product = Product(
            name="Гітара",
            instrument_type="Струнний",
            brand="Yamaha",
            material="Метал",
            price=Decimal("1000.00"),
        )

        product.save()

        self.assertTrue(Product.objects.filter(pk=product.pk).exists())


class ProductViewsTests(TestCase):
    def test_initial_inventory_has_ten_products(self):
        self.assertEqual(Product.objects.count(), 10)

    def test_products_page_renders_inventory_as_an_html_table(self):
        Product.objects.create(
            name="Тестова гітара",
            instrument_type="Струнний",
            brand="Yamaha",
            material="Дерево",
            price=Decimal("1250.50"),
        )

        response = self.client.get("/products")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<table>", html=False)
        self.assertContains(response, "<th>Назва</th>", html=False)
        self.assertContains(response, "Тестова гітара")
        self.assertContains(response, "1250.50")

    def test_replenish_creates_the_requested_number_of_products(self):
        starting_count = Product.objects.count()

        response = self.client.get("/replenish/3")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), "Додано 3 нових записів")
        self.assertEqual(Product.objects.count(), starting_count + 3)
        for product in Product.objects.order_by("-id")[:3]:
            self.assertTrue(product.name)
            self.assertTrue(product.instrument_type)
            self.assertTrue(product.brand)
            self.assertTrue(product.material)
            self.assertGreater(product.price, 0)
