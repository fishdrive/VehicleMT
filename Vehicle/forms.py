from datetime import date
from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Vehicle


class VehicleForm(forms.ModelForm):
    class Meta:
        model = Vehicle
        fields = ["year", "make", "model", "current_mileage"]
        labels = {"current_mileage": "Current mileage"}
        error_messages = {
            "year": {"invalid": "Enter a whole-number year."},
        }

    def clean_year(self):
        year = self.cleaned_data["year"]
        if year < 1886 or year > date.today().year + 1:
            raise forms.ValidationError("Enter a year between 1886 and next year.")
        return year
