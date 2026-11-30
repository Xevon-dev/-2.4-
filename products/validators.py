from decimal import Decimal

from django.core.exceptions import ValidationError
from django.utils.deconstruct import deconstructible


INSTRUMENT_TYPES = ("Струнний", "Клавішний", "Духовий", "Ударний")
UNSPECIFIED_MATERIALS = {"невідомо", "невідомий", "різне", "інше", "будь-який"}


def validate_instrument_type(value):
    if value not in INSTRUMENT_TYPES:
        raise ValidationError(
            "Оберіть коректний тип музичного інструмента.",
            code="invalid_instrument_type",
        )


def validate_material(value):
    if value.strip().casefold() in UNSPECIFIED_MATERIALS:
        raise ValidationError(
            "Уточніть матеріал музичного інструмента.",
            code="unspecified_material",
        )


@deconstructible
class InstrumentPriceValidator:
    def __init__(self, minimum=Decimal("0.01"), maximum=Decimal("10000000.00")):
        self.minimum = Decimal(str(minimum))
        self.maximum = Decimal(str(maximum))

    def __call__(self, value):
        if not self.minimum <= value <= self.maximum:
            raise ValidationError(
                "Ціна музичного інструмента має бути від %(minimum)s до %(maximum)s грн.",
                code="invalid_instrument_price",
                params={
                    "minimum": f"{self.minimum:.2f}",
                    "maximum": f"{self.maximum:.2f}",
                },
            )

    def __eq__(self, other):
        return (
            isinstance(other, self.__class__)
            and self.minimum == other.minimum
            and self.maximum == other.maximum
        )
