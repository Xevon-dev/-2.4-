import uuid

from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone

from .validators import (
    InstrumentPriceValidator,
    validate_instrument_type,
    validate_material,
)


WOOD_MATERIALS = ("дерев", "ялина", "клен", "вільха", "тополя", "басвуд")


class BaseTrackedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    uuid = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)

    class Meta:
        abstract = True


class Category(BaseTrackedModel):
    name = models.CharField(max_length=100)
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="children",
    )

    def full_path(self):
        names = []
        category = self
        while category is not None:
            names.append(category.name)
            category = category.parent
        return " → ".join(reversed(names))

    def __str__(self):
        return self.full_path()


class Warehouse(BaseTrackedModel):
    title = models.CharField(max_length=100)
    address = models.CharField(max_length=200)
    manager_name = models.CharField(max_length=100)

    def __str__(self):
        return self.title


class Product(BaseTrackedModel):
    name = models.CharField(max_length=100)
    instrument_type = models.CharField(max_length=50, validators=[validate_instrument_type])
    brand = models.CharField(max_length=50)
    material = models.CharField(max_length=50, validators=[validate_material])
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[InstrumentPriceValidator()],
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="products",
    )
    warehouses = models.ManyToManyField(
        Warehouse,
        through="InventoryRecord",
        related_name="products",
    )

    class Meta:
        unique_together = (("name", "category"),)

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()
        if (
            self.instrument_type == "Струнний"
            and self.material
            and not any(word in self.material.casefold() for word in WOOD_MATERIALS)
        ):
            raise ValidationError(
                {
                    "material": ValidationError(
                        "Для струнного інструмента вкажіть деревину корпусу.",
                        code="string_instrument_requires_wood",
                    )
                }
            )


class InventoryRecord(BaseTrackedModel):
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="inventory_records",
    )
    warehouse = models.ForeignKey(
        Warehouse,
        on_delete=models.CASCADE,
        related_name="inventory_records",
    )
    quantity = models.PositiveIntegerField()
    last_restock = models.DateTimeField(default=timezone.now)
    min_required = models.PositiveIntegerField()

    class Meta:
        unique_together = (("product", "warehouse"),)

    def is_below_minimum(self):
        return self.quantity < self.min_required

    def __str__(self):
        return f"{self.product} — {self.warehouse}"
