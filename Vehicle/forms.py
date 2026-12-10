from datetime import date

from django import forms

from .models import ServiceLog, Vehicle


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
