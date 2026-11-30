import random
from decimal import Decimal

from django.contrib import messages
from django.contrib.messages import get_messages
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, redirect
from django.utils.html import escape
from django.urls import reverse
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods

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
        f'<td><a href="{reverse("delete_product", args=[product.pk])}">Видалити</a></td>'
        "</tr>"
        for product in products
    )
    notices = "".join(
        f'<p class="{escape(message.tags)}">{escape(message)}</p>'
        for message in get_messages(request)
    )
    content = (
        "<!doctype html><html lang=\"uk\"><meta charset=\"utf-8\">"
        "<title>Склад музичних інструментів</title><body>"
        f"<h1>Склад музичних інструментів</h1>{notices}"
        "<table><thead><tr><th>Назва</th><th>Тип</th><th>Бренд</th>"
        "<th>Матеріал</th><th>Ціна</th><th>Дії</th></tr></thead>"
        f"<tbody>{rows}</tbody></table></body></html>"
    )
    return HttpResponse(content)


def random_product():
    instrument_type = random.choice(PRODUCT_CHOICES["instrument_type"])
    materials = (
        ["Дерево", "Клен", "Ялина"]
        if instrument_type == "Струнний"
        else PRODUCT_CHOICES["material"]
    )
    return Product(
        name=random.choice(PRODUCT_CHOICES["name"]),
        instrument_type=instrument_type,
        brand=random.choice(PRODUCT_CHOICES["brand"]),
        material=random.choice(materials),
        price=Decimal(random.randint(100, 100000)) / Decimal("100"),
    )


def replenish(request, count):
    products = [random_product() for _ in range(count)]
    Product.objects.bulk_create(products)
    return HttpResponse(f"Додано {count} нових записів")


@require_http_methods(["GET", "POST"])
@csrf_protect
def delete_product(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == "POST":
        name = product.name
        product.delete()
        messages.success(request, f"Товар «{name}» видалено.")
        return redirect("product_list")

    content = (
        "<!doctype html><html lang=\"uk\"><meta charset=\"utf-8\">"
        "<title>Підтвердження видалення</title><body>"
        f"<p>Ви справді хочете видалити «{escape(product.name)}»?</p>"
        '<form method="post">'
        f'<input type="hidden" name="csrfmiddlewaretoken" value="{escape(get_token(request))}">'
        '<button type="submit">Видалити</button></form></body></html>'
    )
    return HttpResponse(content)
