from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .forms import VehicleForm
from .models import Vehicle


class VehicleFormTests(TestCase):
    def test_year_rejects_letters(self):
        form = VehicleForm(
            data={
                "year": "abcd",
                "make": "Toyota",
                "model": "Camry",
                "current_mileage": 1000,
            }
        )

        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors["year"], ["Enter a whole-number year."])


class VehicleViewTests(TestCase):
    def test_vehicle_create_requires_login(self):
        response = self.client.get(reverse("vehicle_create"))

        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('vehicle_create')}",
            fetch_redirect_response=False,
        )

    def test_vehicle_create_assigns_logged_in_user_as_owner(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)

        response = self.client.post(
            reverse("vehicle_create"),
            {
                "year": 2020,
                "make": "Toyota",
                "model": "Camry",
                "current_mileage": 1000,
            },
        )

        self.assertRedirects(
            response, reverse("vehicle_list"), fetch_redirect_response=False
        )
        vehicle = Vehicle.objects.get()
        self.assertEqual(vehicle.owner, user)
