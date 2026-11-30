from decimal import Decimal

from django.test import TestCase

from .models import Product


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
