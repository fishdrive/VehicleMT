from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.db import models


class Vehicle(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="vehicles")
    year = models.PositiveSmallIntegerField()
    make = models.CharField(max_length=50)
    model = models.CharField(max_length=50)
    current_mileage = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.year} {self.make} {self.model}"

    def total_spent(self):
        from django.db.models import Sum

        service_total = self.service_logs.aggregate(total=Sum("cost"))["total"] or 0
        modification_total = (
            self.modifications.aggregate(total=Sum("cost"))["total"] or 0
        )
        return service_total + modification_total


class ServiceLog(models.Model):
    SERVICE_TYPES = [
        ("oil", "Oil change"),
        ("tires", "Tire rotation"),
        ("brakes", "Brake service"),
        ("fluids", "Fluid top-up"),
        ("other", "Other"),
    ]
    vehicle = models.ForeignKey(
        Vehicle, on_delete=models.CASCADE, related_name="service_logs"
    )
    service_type = models.CharField(max_length=20, choices=SERVICE_TYPES)
    date = models.DateField()
    mileage = models.PositiveIntegerField()
    cost = models.DecimalField(
        max_digits=8, decimal_places=2, validators=[MinValueValidator(0)]
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date", "-mileage"]

    def __str__(self):
        return f"{self.get_service_type_display()} on {self.date}"


class Modification(models.Model):
    CATEGORIES = [
        ("engine", "Engine"),
        ("suspension", "Suspension"),
        ("exhaust", "Exhaust"),
        ("wheels", "Wheels and tires"),
        ("interior", "Interior"),
        ("exterior", "Exterior"),
    ]
    vehicle = models.ForeignKey(
        Vehicle, on_delete=models.CASCADE, related_name="modifications"
    )
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=20, choices=CATEGORIES)
    date_installed = models.DateField()
    cost = models.DecimalField(
        max_digits=8, decimal_places=2, validators=[MinValueValidator(0)]
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-date_installed"]

    def __str__(self):
        return self.name


class FuelLog(models.Model):
    vehicle = models.ForeignKey(
        Vehicle, on_delete=models.CASCADE, related_name="fuel_logs"
    )
    date = models.DateField()
    mileage = models.PositiveIntegerField(
        help_text="Odometer reading at the pump."
    )
    gallons = models.DecimalField(
        max_digits=6,
        decimal_places=3,
        validators=[MinValueValidator(Decimal("0.01"))],
        help_text="Fill the tank completely each time for accurate MPG.",
    )
    total_cost = models.DecimalField(
        max_digits=7,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
    )

    class Meta:
        ordering = ["-date", "-mileage"]

    def __str__(self):
        return f"Fill-up on {self.date}"
