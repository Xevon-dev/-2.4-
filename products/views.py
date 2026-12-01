import random
from decimal import Decimal

from django.contrib import messages
from django.contrib.messages import get_messages
from django.db import transaction
from django.db.models import F
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.utils import timezone
from django.utils.html import escape
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_http_methods, require_POST

from .models import Category, InventoryRecord, Product, Warehouse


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
    products = Product.objects.select_related("category").order_by("id")
    rows = "".join(
        "<tr>"
        f"<td>{escape(product.name)}</td>"
        f"<td>{escape(product.category.full_path())}</td>"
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
        "<table><thead><tr><th>Назва</th><th>Категорія</th><th>Тип</th><th>Бренд</th>"
        "<th>Матеріал</th><th>Ціна</th><th>Дії</th></tr></thead>"
        f"<tbody>{rows}</tbody></table></body></html>"
    )
    return HttpResponse(content)


def inventory_rows(records, highlight_low_stock=False):
    rows = []
    for record in records:
        style = (
            ' style="background-color: #ffcccc;"'
            if highlight_low_stock and record.is_below_minimum()
            else ""
        )
        rows.append(
            f"<tr{style}>"
            f"<td>{escape(record.product.name)}</td>"
            f"<td>{escape(record.warehouse.title)}</td>"
            f"<td>{record.quantity}</td>"
            f"<td>{record.min_required}</td>"
            f"<td>{record.last_restock:%Y-%m-%d %H:%M}</td>"
            "</tr>"
        )
    return "".join(rows)


def inventory_list(request):
    records = InventoryRecord.objects.select_related(
        "product", "warehouse"
    ).order_by("warehouse__title", "product__name")
    content = (
        "<!doctype html><html lang=\"uk\"><meta charset=\"utf-8\">"
        "<title>Залишки на складах</title><body><h1>Залишки на складах</h1>"
        '<table><thead><tr><th>Товар</th><th>Склад</th><th>Кількість</th>'
        "<th>Мінімум</th><th>Поповнено</th></tr></thead>"
        f"<tbody>{inventory_rows(records)}</tbody></table></body></html>"
    )
    return HttpResponse(content)


@require_POST
@csrf_protect
def inventory_replenish(request, count):
    with transaction.atomic():
        products = list(Product.objects.select_for_update().order_by("id"))
        warehouses = list(Warehouse.objects.select_for_update().order_by("id"))
        existing_pairs = set(
            InventoryRecord.objects.values_list("product_id", "warehouse_id")
        )
        candidates = [
            (product, warehouse)
            for product in products
            for warehouse in warehouses
            if (product.pk, warehouse.pk) not in existing_pairs
        ]
        random.shuffle(candidates)
        now = timezone.now()
        records = [
            InventoryRecord(
                product=product,
                warehouse=warehouse,
                quantity=random.randint(1, 50),
                last_restock=now,
                min_required=random.randint(2, 10),
            )
            for product, warehouse in candidates[:count]
        ]
        InventoryRecord.objects.bulk_create(records)

    return HttpResponse(f"Додано {len(records)} записів")


def inventory_alerts(request):
    records = (
        InventoryRecord.objects.select_related("product", "warehouse")
        .filter(quantity__lt=F("min_required"))
        .order_by("warehouse__title", "product__name")
    )
    content = (
        "<!doctype html><html lang=\"uk\"><meta charset=\"utf-8\">"
        "<title>Низькі залишки</title><body><h1>Низькі залишки</h1>"
        '<table><thead><tr><th>Товар</th><th>Склад</th><th>Кількість</th>'
        "<th>Мінімум</th><th>Поповнено</th></tr></thead>"
        f'<tbody>{inventory_rows(records, highlight_low_stock=True)}</tbody></table></body></html>'
    )
    return HttpResponse(content)


def random_product(used_names):
    instrument_type = random.choice(PRODUCT_CHOICES["instrument_type"])
    category = Category.objects.get(
        name=instrument_type,
        parent__name="Музичні інструменти",
    )
    category_names = used_names.setdefault(
        category.pk,
        set(
            Product.objects.filter(category=category).values_list(
                "name",
                flat=True,
            )
        ),
    )
    available_names = [
        name for name in PRODUCT_CHOICES["name"] if name not in category_names
    ]
    if available_names:
        name = random.choice(available_names)
    else:
        base_name = random.choice(PRODUCT_CHOICES["name"])
        name = base_name
        suffix = 1
        while name in category_names:
            name = f"{base_name} {suffix}"
            suffix += 1
    category_names.add(name)

    materials = (
        ["Дерево", "Клен", "Ялина"]
        if instrument_type == "Струнний"
        else PRODUCT_CHOICES["material"]
    )
    return Product(
        name=name,
        instrument_type=instrument_type,
        brand=random.choice(PRODUCT_CHOICES["brand"]),
        material=random.choice(materials),
        price=Decimal(random.randint(100, 100000)) / Decimal("100"),
        category=category,
    )


def replenish(request, count):
    used_names = {}
    products = [random_product(used_names) for _ in range(count)]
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
