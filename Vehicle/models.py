from django.db import models
from django.contrib.auth.models import User


class Vehicle(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="vehicles")
    year = models.PositiveSmallIntegerField()
    make = models.CharField(max_length=50)
    model = models.CharField(max_length=50)
    current_mileage = models.PositiveIntegerField()

    def __str__(self):
        return f"{self.year} {self.make} {self.model}"
