from decimal import Decimal

from django.db import migrations, models


INITIAL_PRODUCTS = [
    ("Акустична гітара Yamaha F310", "Струнний", "Yamaha", "Ялина", "7499.00"),
    ("Електрогітара Fender Player", "Струнний", "Fender", "Вільха", "32999.00"),
    ("Бас-гітара Ibanez GSR200", "Струнний", "Ibanez", "Тополя", "11999.00"),
    ("Цифрове піаніно Casio CDP-S110", "Клавішний", "Casio", "Пластик", "17999.00"),
    ("Скрипка Yamaha V5", "Струнний", "Yamaha", "Клен", "14999.00"),
    ("Флейта Yamaha YFL-212", "Духовий", "Yamaha", "Срібло", "27999.00"),
    ("Саксофон Yamaha YAS-280", "Духовий", "Yamaha", "Латунь", "49999.00"),
    ("Укулеле Fender Venice", "Струнний", "Fender", "Басвуд", "2999.00"),
    ("Електронні барабани Roland TD-02K", "Ударний", "Roland", "Метал і пластик", "22999.00"),
    ("Синтезатор Yamaha PSR-E373", "Клавішний", "Yamaha", "Пластик", "12999.00"),
]


def add_initial_products(apps, schema_editor):
    Product = apps.get_model("products", "Product")
    Product.objects.using(schema_editor.connection.alias).bulk_create(
        [
            Product(
                name=name,
                instrument_type=instrument_type,
                brand=brand,
                material=material,
                price=Decimal(price),
            )
            for name, instrument_type, brand, material, price in INITIAL_PRODUCTS
        ]
    )


def remove_initial_products(apps, schema_editor):
    Product = apps.get_model("products", "Product")
    Product.objects.using(schema_editor.connection.alias).filter(
        name__in=[product[0] for product in INITIAL_PRODUCTS]
    ).delete()


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Product",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100)),
                ("instrument_type", models.CharField(max_length=50)),
                ("brand", models.CharField(max_length=50)),
                ("material", models.CharField(max_length=50)),
                ("price", models.DecimalField(decimal_places=2, max_digits=10)),
            ],
        ),
        migrations.RunPython(add_initial_products, remove_initial_products),
    ]
