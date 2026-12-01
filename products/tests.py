import uuid
from decimal import Decimal
from unittest.mock import patch

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection, transaction
from django.db.models.deletion import ProtectedError
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import ProductForm
from .models import BaseTrackedModel, Category, InventoryRecord, Product, Warehouse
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
        self.assertIn("Ціна музичного інструмента", str(error.exception))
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
            category=Category.objects.get(name="Струнний"),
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
            category=Category.objects.get(name="Струнний"),
        )

        product.save()

        self.assertTrue(Product.objects.filter(pk=product.pk).exists())


class ProductFormTests(TestCase):
    def form_data(self, **overrides):
        data = {
            "name": "Гітара",
            "instrument_type": "Струнний",
            "brand": "yamaha",
            "material": "Дерево",
            "price": "1200.00",
            "category": str(Category.objects.get(name="Струнний").pk),
        }
        data.update(overrides)
        return data

    def test_name_clean_rejects_short_names_in_ukrainian(self):
        form = ProductForm(data=self.form_data(name="12"))

        self.assertFalse(form.is_valid())
        error = form.errors.as_data()["name"][0]
        self.assertEqual(error.code, "name_too_short")
        self.assertIn("Назва інструмента", str(error))

    def test_brand_clean_normalizes_value(self):
        form = ProductForm(data=self.form_data(brand="  yamaha  "))

        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["brand"], "Yamaha")
        product = form.save()
        self.assertEqual(Product.objects.get(pk=product.pk).brand, "Yamaha")

    def test_required_field_errors_are_in_ukrainian(self):
        form = ProductForm(data={})

        self.assertFalse(form.is_valid())
        self.assertIn("Це поле обов’язкове.", str(form.errors))

    def test_form_clean_adds_cross_field_error_to_name(self):
        form = ProductForm(data=self.form_data(name="Саксофон", instrument_type="Ударний"))

        self.assertFalse(form.is_valid())
        error = form.errors.as_data()["name"][0]
        self.assertEqual(error.code, "name_does_not_match_type")
        self.assertIn("Для ударного інструмента", str(error))


class InventoryModelTests(TestCase):
    def setUp(self):
        self.category = Category.objects.get(name="Струнний")
        self.warehouse = Warehouse.objects.first()
        self.product = Product.objects.create(
            name="Тестова модель",
            instrument_type="Струнний",
            brand="Yamaha",
            material="Дерево",
            price=Decimal("1000.00"),
            category=self.category,
        )

    def test_base_model_is_abstract_and_all_models_have_tracking_fields(self):
        self.assertTrue(BaseTrackedModel._meta.abstract)
        self.assertNotIn(
            BaseTrackedModel._meta.db_table,
            connection.introspection.table_names(),
        )
        record = InventoryRecord.objects.create(
            product=self.product,
            warehouse=self.warehouse,
            quantity=5,
            min_required=3,
        )
        for instance in (self.category, self.warehouse, self.product, record):
            self.assertIsInstance(instance.uuid, uuid.UUID)
            self.assertIsNotNone(instance.created_at)
            self.assertIsNotNone(instance.updated_at)

    def test_category_path_and_parent_set_null(self):
        root = Category.objects.create(name="Смичкові")
        branch = Category.objects.create(name="Скрипки", parent=root)
        leaf = Category.objects.create(name="Акустичні", parent=branch)

        self.assertEqual(leaf.full_path(), "Смичкові → Скрипки → Акустичні")

        branch.delete()
        leaf.refresh_from_db()
        self.assertIsNone(leaf.parent)
        self.assertEqual(leaf.full_path(), "Акустичні")

    def test_category_protects_products(self):
        with self.assertRaises(ProtectedError):
            self.category.delete()

    def test_product_and_inventory_pairs_are_unique(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Product.objects.create(
                    name=self.product.name,
                    instrument_type="Струнний",
                    brand="Fender",
                    material="Дерево",
                    price=Decimal("1200.00"),
                    category=self.category,
                )

        InventoryRecord.objects.create(
            product=self.product,
            warehouse=self.warehouse,
            quantity=4,
            min_required=2,
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                InventoryRecord.objects.create(
                    product=self.product,
                    warehouse=self.warehouse,
                    quantity=3,
                    min_required=2,
                )

    def test_inventory_record_updates_product_warehouses_and_cascades(self):
        record = InventoryRecord.objects.create(
            product=self.product,
            warehouse=self.warehouse,
            quantity=1,
            min_required=5,
        )
        self.assertEqual(list(self.product.warehouses.all()), [self.warehouse])
        self.assertTrue(record.is_below_minimum())
        record.quantity = 5
        self.assertFalse(record.is_below_minimum())

        self.product.delete()
        self.assertFalse(InventoryRecord.objects.filter(pk=record.pk).exists())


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
            category=Category.objects.get(name="Струнний"),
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

    @patch(
        "products.views.random.choice",
        side_effect=["Струнний", "Гітара", "Yamaha", "Клен"],
    )
    def test_replenish_uses_wood_for_string_instruments(self, random_choice):
        response = self.client.get("/replenish/1")
        product = Product.objects.latest("id")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(product.material, "Клен")
        product.full_clean()


class ProductDeletionTests(TestCase):
    def setUp(self):
        self.product = Product.objects.create(
            name="Гітара для видалення",
            instrument_type="Струнний",
            brand="Yamaha",
            material="Дерево",
            price=Decimal("1000.00"),
            category=Category.objects.get(name="Струнний"),
        )
        self.url = reverse("delete_product", args=[self.product.pk])

    def test_get_displays_confirmation_without_deleting(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.product.name)
        self.assertContains(response, '<form method="post">', html=False)
        self.assertContains(response, 'name="csrfmiddlewaretoken"', html=False)
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())

    def test_delete_requires_csrf_and_post_then_shows_success_message(self):
        client = Client(enforce_csrf_checks=True)
        client.get(self.url)

        rejected = client.post(self.url)
        self.assertEqual(rejected.status_code, 403)
        self.assertTrue(Product.objects.filter(pk=self.product.pk).exists())

        csrf_token = client.cookies["csrftoken"].value
        response = client.post(
            self.url,
            {"csrfmiddlewaretoken": csrf_token},
            follow=True,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.redirect_chain, [("/products", 302)])
        self.assertFalse(Product.objects.filter(pk=self.product.pk).exists())
        self.assertContains(response, "Товар «Гітара для видалення» видалено.")

    def test_validation_language_is_ukrainian(self):
        self.assertEqual(settings.LANGUAGE_CODE, "uk")


class InventoryViewsTests(TestCase):
    def test_post_replenish_creates_valid_unique_records(self):
        before = timezone.now()
        response = self.client.post(reverse("inventory_replenish", args=[5]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.decode(), "Додано 5 записів")
        records = list(InventoryRecord.objects.all())
        self.assertEqual(len(records), 5)
        self.assertEqual(len({(r.product_id, r.warehouse_id) for r in records}), 5)
        for record in records:
            self.assertTrue(1 <= record.quantity <= 50)
            self.assertTrue(2 <= record.min_required <= 10)
            self.assertGreaterEqual(record.last_restock, before)
            self.assertLessEqual(record.last_restock, timezone.now())

        self.client.post(reverse("inventory_replenish", args=[5]))
        records = list(InventoryRecord.objects.all())
        self.assertEqual(len(records), 10)
        self.assertEqual(len({(r.product_id, r.warehouse_id) for r in records}), 10)

    def test_replenish_requires_post(self):
        response = self.client.get(reverse("inventory_replenish", args=[1]))

        self.assertEqual(response.status_code, 405)
        self.assertEqual(InventoryRecord.objects.count(), 0)

    def test_inventory_page_lists_stock_details(self):
        product = Product.objects.first()
        warehouse = Warehouse.objects.first()
        InventoryRecord.objects.create(
            product=product,
            warehouse=warehouse,
            quantity=7,
            min_required=4,
        )

        response = self.client.get(reverse("inventory_list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, product.name)
        self.assertContains(response, warehouse.title)
        self.assertContains(response, "<td>7</td>", html=False)
        self.assertContains(response, "<td>4</td>", html=False)

    def test_alert_page_shows_only_low_stock_in_red(self):
        products = list(Product.objects.order_by("id")[:2])
        warehouse = Warehouse.objects.first()
        InventoryRecord.objects.create(
            product=products[0],
            warehouse=warehouse,
            quantity=1,
            min_required=5,
        )
        InventoryRecord.objects.create(
            product=products[1],
            warehouse=warehouse,
            quantity=8,
            min_required=5,
        )

        response = self.client.get(reverse("inventory_alerts"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, products[0].name)
        self.assertNotContains(response, products[1].name)
        self.assertContains(response, 'style="background-color: #ffcccc;"', html=False)
