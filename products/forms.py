from django import forms
from django.core.exceptions import ValidationError

from .models import Product


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = [
            "name",
            "instrument_type",
            "brand",
            "material",
            "price",
            "category",
        ]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.error_messages.update(
                {
                    "required": "Це поле обов’язкове.",
                    "invalid": "Введіть коректне значення.",
                    "max_length": "Значення задовге.",
                }
            )

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if len(name) < 3:
            raise ValidationError(
                "Назва інструмента має містити щонайменше три символи.",
                code="name_too_short",
            )
        return name

    def clean_brand(self):
        return self.cleaned_data["brand"].strip().title()

    def clean(self):
        cleaned_data = super().clean()
        name = cleaned_data.get("name", "").casefold()
        instrument_type = cleaned_data.get("instrument_type")
        percussion_names = ("барабан", "ксилофон", "тамбур", "перкус", "таріл")
        if (
            instrument_type == "Ударний"
            and name
            and not any(word in name for word in percussion_names)
        ):
            self.add_error(
                "name",
                ValidationError(
                    "Для ударного інструмента уточніть його назву, наприклад барабани.",
                    code="name_does_not_match_type",
                ),
            )
        return cleaned_data
