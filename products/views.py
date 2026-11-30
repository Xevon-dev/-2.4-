import random
from decimal import Decimal

from django.http import HttpResponse
from django.utils.html import escape

from .models import Product


PRODUCT_CHOICES = {
    "name": [
        "Акустична гітара",
        "Електрогітара",
        "Бас-гітара",
        "Цифрове піаніно",
        "Скрипка",
        "Флейта",
        "Саксофон",
        "Укулеле",
        "Барабани",
        "Клавішний синтезатор",
    ],
    "instrument_type": [
        "Струнний",
        "Клавішний",
        "Духовий",
        "Ударний",
    ],
    "brand": ["Yamaha", "Fender", "Roland", "Casio", "Ibanez", "Cort"],
    "material": ["Дерево", "Метал", "Пластик", "Клен", "Ялина"],
}


def product_list(request):
    products = Product.objects.all().order_by("id")
    rows = "".join(
        "<tr>"
        f"<td>{escape(product.name)}</td>"
        f"<td>{escape(product.instrument_type)}</td>"
        f"<td>{escape(product.brand)}</td>"
        f"<td>{escape(product.material)}</td>"
        f"<td>{product.price:.2f}</td>"
        "</tr>"
        for product in products
    )
    content = (
        "<!doctype html><html lang=\"uk\"><meta charset=\"utf-8\">"
        "<title>Склад музичних інструментів</title><body>"
        "<h1>Склад музичних інструментів</h1>"
        "<table><thead><tr><th>Назва</th><th>Тип</th><th>Бренд</th>"
        "<th>Матеріал</th><th>Ціна</th></tr></thead>"
        f"<tbody>{rows}</tbody></table></body></html>"
    )
    return HttpResponse(content)


def replenish(request, count):
    products = [
        Product(
            name=random.choice(PRODUCT_CHOICES["name"]),
            instrument_type=random.choice(PRODUCT_CHOICES["instrument_type"]),
            brand=random.choice(PRODUCT_CHOICES["brand"]),
            material=random.choice(PRODUCT_CHOICES["material"]),
            price=Decimal(random.randint(100, 100000)) / Decimal("100"),
        )
        for _ in range(count)
    ]
    Product.objects.bulk_create(products)
    return HttpResponse(f"Додано {count} нових записів")
