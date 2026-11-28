from django import forms
from django.conf import settings

from .models import Order

COUNTRY_NAMES = {
    "DE": "Германия", "AT": "Австрия", "CH": "Швейцария", "FR": "Франция", "NL": "Нидерланды",
    "BE": "Бельгия", "LU": "Люксембург", "IT": "Италия", "ES": "Испания", "PT": "Португалия",
    "PL": "Польша", "CZ": "Чехия", "SK": "Словакия", "LT": "Литва", "LV": "Латвия", "EE": "Эстония",
    "FI": "Финляндия", "SE": "Швеция", "DK": "Дания", "NO": "Норвегия", "IE": "Ирландия",
    "GB": "Великобритания", "US": "США", "CA": "Канада", "IL": "Израиль", "CY": "Кипр",
    "GR": "Греция", "HU": "Венгрия", "RO": "Румыния", "BG": "Болгария", "HR": "Хорватия",
    "SI": "Словения", "UA": "Украина", "MD": "Молдова", "GE": "Грузия",
}


def country_choices():
    return [(c, COUNTRY_NAMES.get(c, c)) for c in settings.SHOP_SHIPPING_COUNTRIES]


class CheckoutForm(forms.ModelForm):
    agree = forms.BooleanField(label="Согласен(на) с условиями доставки, возврата и обработкой персональных данных")

    class Meta:
        model = Order
        fields = ["first_name", "last_name", "email", "phone", "country", "city", "postal_code", "address",
                  "comment"]
        widgets = {
            "comment": forms.Textarea(attrs={"rows": 3, "placeholder": "Например, удобное время доставки"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "phone": forms.TextInput(attrs={"autocomplete": "tel", "inputmode": "tel"}),
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
            "city": forms.TextInput(attrs={"autocomplete": "address-level2"}),
            "postal_code": forms.TextInput(attrs={"autocomplete": "postal-code"}),
            "address": forms.TextInput(attrs={"autocomplete": "street-address",
                                              "placeholder": "Улица, дом, квартира"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["country"] = forms.ChoiceField(label="Страна", choices=country_choices())
