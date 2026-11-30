from django.db import models
from django.core.exceptions import ValidationError

from .validators import (
    InstrumentPriceValidator,
    validate_instrument_type,
    validate_material,
)


WOOD_MATERIALS = ("дерев", "ялина", "клен", "вільха", "тополя", "басвуд")


class Product(models.Model):
    name = models.CharField(max_length=100)
    instrument_type = models.CharField(max_length=50, validators=[validate_instrument_type])
    brand = models.CharField(max_length=50)
    material = models.CharField(max_length=50, validators=[validate_material])
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[InstrumentPriceValidator()],
    )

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
