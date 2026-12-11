from datetime import date

from django import forms

from .models import FuelLog, Modification, ServiceLog, Vehicle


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


class ServiceLogForm(forms.ModelForm):
    class Meta:
        model = ServiceLog
        fields = ["service_type", "date", "mileage", "cost", "notes"]
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, vehicle=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.vehicle = vehicle

    def clean(self):
        cleaned = super().clean()
        log_date = cleaned.get("date")
        mileage = cleaned.get("mileage")
        if log_date and mileage is not None:
            if log_date > date.today():
                self.add_error("date", "Date can't be in the future.")
            if self.vehicle:
                previous = (
                    self.vehicle.service_logs.filter(date__lte=log_date)
                    .exclude(pk=self.instance.pk)
                    .order_by("-date", "-mileage")
                    .first()
                )
                if previous and mileage < previous.mileage:
                    self.add_error(
                        "mileage",
                        f"Mileage can't be lower than {previous.mileage:,} mi, your previous entry.",
                    )
        return cleaned


class ModificationForm(forms.ModelForm):
    class Meta:
        model = Modification
        fields = ["name", "category", "date_installed", "cost", "notes"]
        widgets = {
            "date_installed": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 2}),
        }
        labels = {"name": "Modification", "date_installed": "Date installed"}

    def clean_date_installed(self):
        installed_date = self.cleaned_data["date_installed"]
        if installed_date > date.today():
            raise forms.ValidationError("Date can't be in the future.")
        return installed_date


class FuelLogForm(forms.ModelForm):
    class Meta:
        model = FuelLog
        fields = ["date", "mileage", "gallons", "total_cost"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}
        labels = {
            "mileage": "Odometer",
            "gallons": "Gallons added",
            "total_cost": "Total cost (optional)",
        }

    def __init__(self, *args, vehicle=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.vehicle = vehicle

    def clean(self):
        cleaned = super().clean()
        fill_date = cleaned.get("date")
        mileage = cleaned.get("mileage")
        if fill_date and mileage is not None:
            if fill_date > date.today():
                self.add_error("date", "Date can't be in the future.")
            if self.vehicle:
                previous = (
                    self.vehicle.fuel_logs.filter(date__lte=fill_date)
                    .exclude(pk=self.instance.pk)
                    .order_by("-date", "-mileage")
                    .first()
                )
                if previous and mileage <= previous.mileage:
                    self.add_error(
                        "mileage",
                        f"Odometer must be higher than {previous.mileage:,} mi, your previous fill-up.",
                    )
        return cleaned
