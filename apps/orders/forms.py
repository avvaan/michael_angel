from django import forms

from .models import Order


class CheckoutForm(forms.ModelForm):
    agree = forms.BooleanField(label="I agree to the shipping and returns policy and the privacy policy")

    class Meta:
        model = Order
        fields = ["first_name", "last_name", "email", "phone", "address", "address2", "city", "state",
                  "postal_code", "comment"]
        widgets = {
            "comment": forms.Textarea(attrs={"rows": 3, "placeholder": "Anything we should know? Gift note, embroidery name…"}),
            "email": forms.EmailInput(attrs={"autocomplete": "email"}),
            "phone": forms.TextInput(attrs={"autocomplete": "tel", "inputmode": "tel",
                                            "placeholder": "(555) 123-4567"}),
            "first_name": forms.TextInput(attrs={"autocomplete": "given-name"}),
            "last_name": forms.TextInput(attrs={"autocomplete": "family-name"}),
            "address": forms.TextInput(attrs={"autocomplete": "address-line1", "placeholder": "123 Main St"}),
            "address2": forms.TextInput(attrs={"autocomplete": "address-line2", "placeholder": "Apt 4B"}),
            "city": forms.TextInput(attrs={"autocomplete": "address-level2"}),
            "state": forms.Select(attrs={"autocomplete": "address-level1"}),
            "postal_code": forms.TextInput(attrs={"autocomplete": "postal-code", "inputmode": "numeric",
                                                  "placeholder": "10001"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["state"].choices = [("", "Select a state")] + list(self.fields["state"].choices)[1:]
        self.fields["postal_code"].widget.attrs["maxlength"] = 10
