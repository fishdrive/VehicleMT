from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .forms import ModificationForm, ServiceLogForm, VehicleForm
from .models import Modification, ServiceLog, Vehicle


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

    def test_service_log_mileage_cannot_drop_below_previous_entry(self):
        user = User.objects.create_user(username="driver", password="test-password")
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )
        ServiceLog.objects.create(
            vehicle=vehicle,
            service_type="oil",
            date=date(2024, 1, 1),
            mileage=50000,
            cost="30.00",
        )
        form = ServiceLogForm(
            data={
                "service_type": "oil",
                "date": "2024-02-01",
                "mileage": 40000,
                "cost": "30.00",
                "notes": "",
            },
            vehicle=vehicle,
        )

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors["mileage"],
            ["Mileage can't be lower than 50,000 mi, your previous entry."],
        )

    def test_modification_form_rejects_future_installation_date(self):
        form = ModificationForm(
            data={
                "name": "Performance exhaust",
                "category": "exhaust",
                "date_installed": (date.today() + timedelta(days=1)).isoformat(),
                "cost": "500.00",
                "notes": "",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors["date_installed"],
            ["Date can't be in the future."],
        )


class VehicleViewTests(TestCase):
    def test_registration_pages_render(self):
        for route_name in ("login", "signup"):
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name))
                self.assertEqual(response.status_code, 200)

    def test_vehicle_list_renders_empty_state(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)

        response = self.client.get(reverse("vehicle_list"))

        self.assertContains(response, "Add your first vehicle")

    def test_vehicle_list_displays_total_spent(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )
        ServiceLog.objects.create(
            vehicle=vehicle,
            service_type="oil",
            date=date.today(),
            mileage=50000,
            cost="30.00",
        )
        Modification.objects.create(
            vehicle=vehicle,
            name="Performance exhaust",
            category="exhaust",
            date_installed=date.today(),
            cost="500.00",
        )

        response = self.client.get(reverse("vehicle_list"))

        self.assertContains(response, "$530.00")

    def test_vehicle_create_form_renders(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)

        response = self.client.get(reverse("vehicle_create"))

        self.assertContains(response, "Save vehicle")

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

    def test_vehicle_edit_updates_owned_vehicle(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )

        get_response = self.client.get(reverse("vehicle_edit", args=[vehicle.pk]))
        self.assertContains(get_response, "Edit vehicle")

        response = self.client.post(
            reverse("vehicle_edit", args=[vehicle.pk]),
            {
                "year": 2021,
                "make": "Toyota",
                "model": "Corolla",
                "current_mileage": 51000,
            },
        )

        self.assertRedirects(
            response,
            reverse("vehicle_detail", args=[vehicle.pk]),
            fetch_redirect_response=False,
        )
        vehicle.refresh_from_db()
        self.assertEqual(vehicle.year, 2021)
        self.assertEqual(vehicle.model, "Corolla")

    def test_vehicle_delete_confirms_and_deletes_related_records(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )
        log = ServiceLog.objects.create(
            vehicle=vehicle,
            service_type="oil",
            date=date(2024, 1, 1),
            mileage=50000,
            cost="30.00",
        )
        modification = Modification.objects.create(
            vehicle=vehicle,
            name="Performance exhaust",
            category="exhaust",
            date_installed=date(2024, 2, 1),
            cost="500.00",
        )

        get_response = self.client.get(reverse("vehicle_delete", args=[vehicle.pk]))
        self.assertContains(
            get_response,
            "This also deletes all of its service logs and modifications.",
        )
        self.assertTrue(Vehicle.objects.filter(pk=vehicle.pk).exists())

        response = self.client.post(reverse("vehicle_delete", args=[vehicle.pk]))

        self.assertRedirects(
            response, reverse("vehicle_list"), fetch_redirect_response=False
        )
        self.assertFalse(Vehicle.objects.filter(pk=vehicle.pk).exists())
        self.assertFalse(ServiceLog.objects.filter(pk=log.pk).exists())
        self.assertFalse(Modification.objects.filter(pk=modification.pk).exists())

    def test_vehicle_edit_and_delete_are_scoped_to_owner(self):
        owner = User.objects.create_user(username="owner", password="test-password")
        other_user = User.objects.create_user(
            username="other", password="test-password"
        )
        vehicle = Vehicle.objects.create(
            owner=owner,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )
        self.client.force_login(other_user)

        for route_name in ("vehicle_edit", "vehicle_delete"):
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name, args=[vehicle.pk]))
                self.assertEqual(response.status_code, 404)

    def test_service_create_updates_vehicle_mileage(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )

        response = self.client.post(
            reverse("service_create", args=[vehicle.pk]),
            {
                "service_type": "oil",
                "date": date.today().isoformat(),
                "mileage": 60000,
                "cost": "30.00",
                "notes": "",
            },
        )

        self.assertRedirects(
            response,
            reverse("vehicle_detail", args=[vehicle.pk]),
            fetch_redirect_response=False,
        )
        self.assertEqual(vehicle.service_logs.get().vehicle_id, vehicle.pk)
        vehicle.refresh_from_db()
        self.assertEqual(vehicle.current_mileage, 60000)

    def test_service_create_rejects_lower_mileage(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)
        today = date.today()
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=60000,
        )
        ServiceLog.objects.create(
            vehicle=vehicle,
            service_type="oil",
            date=today,
            mileage=60000,
            cost="30.00",
        )

        response = self.client.post(
            reverse("service_create", args=[vehicle.pk]),
            {
                "service_type": "tires",
                "date": today.isoformat(),
                "mileage": 50000,
                "cost": "50.00",
                "notes": "",
            },
        )

        self.assertEqual(
            response.context["form"].errors["mileage"],
            ["Mileage can't be lower than 60,000 mi, your previous entry."],
        )
        self.assertEqual(vehicle.service_logs.count(), 1)

    def test_service_create_rejects_future_dates_and_negative_costs(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )
        url = reverse("service_create", args=[vehicle.pk])
        service_data = {
            "service_type": "oil",
            "date": (date.today() + timedelta(days=1)).isoformat(),
            "mileage": 50000,
            "cost": "30.00",
            "notes": "",
        }

        future_date_response = self.client.post(url, service_data)
        self.assertEqual(
            future_date_response.context["form"].errors["date"],
            ["Date can't be in the future."],
        )

        service_data["date"] = date.today().isoformat()
        service_data["cost"] = "-1.00"
        negative_cost_response = self.client.post(url, service_data)
        self.assertEqual(
            negative_cost_response.context["form"].errors["cost"],
            ["Ensure this value is greater than or equal to 0."],
        )
        self.assertEqual(vehicle.service_logs.count(), 0)

    def test_service_edit_updates_existing_log(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )
        log = ServiceLog.objects.create(
            vehicle=vehicle,
            service_type="oil",
            date=date(2024, 1, 1),
            mileage=50000,
            cost="30.00",
        )

        get_response = self.client.get(reverse("service_edit", args=[log.pk]))
        self.assertContains(get_response, "Edit log entry")

        response = self.client.post(
            reverse("service_edit", args=[log.pk]),
            {
                "service_type": "tires",
                "date": date.today().isoformat(),
                "mileage": 51000,
                "cost": "50.00",
                "notes": "Rotated",
            },
        )

        self.assertRedirects(
            response,
            reverse("vehicle_detail", args=[vehicle.pk]),
            fetch_redirect_response=False,
        )
        log.refresh_from_db()
        self.assertEqual(log.service_type, "tires")
        self.assertEqual(log.mileage, 51000)

    def test_service_delete_requires_post_confirmation(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )
        log = ServiceLog.objects.create(
            vehicle=vehicle,
            service_type="oil",
            date=date(2024, 1, 1),
            mileage=50000,
            cost="30.00",
        )

        get_response = self.client.get(reverse("service_delete", args=[log.pk]))
        self.assertContains(get_response, "Delete this entry?")
        self.assertContains(get_response, "This can't be undone.")
        self.assertTrue(ServiceLog.objects.filter(pk=log.pk).exists())

        response = self.client.post(reverse("service_delete", args=[log.pk]))

        self.assertRedirects(
            response,
            reverse("vehicle_detail", args=[vehicle.pk]),
            fetch_redirect_response=False,
        )
        self.assertFalse(ServiceLog.objects.filter(pk=log.pk).exists())

    def test_service_edit_and_delete_are_scoped_to_vehicle_owner(self):
        owner = User.objects.create_user(username="owner", password="test-password")
        other_user = User.objects.create_user(
            username="other", password="test-password"
        )
        vehicle = Vehicle.objects.create(
            owner=owner,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )
        log = ServiceLog.objects.create(
            vehicle=vehicle,
            service_type="oil",
            date=date(2024, 1, 1),
            mileage=50000,
            cost="30.00",
        )
        self.client.force_login(other_user)

        for route_name in ("service_edit", "service_delete"):
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name, args=[log.pk]))
                self.assertEqual(response.status_code, 404)

    def test_vehicle_detail_is_scoped_to_owner(self):
        owner = User.objects.create_user(username="owner", password="test-password")
        other_user = User.objects.create_user(
            username="other", password="test-password"
        )
        vehicle = Vehicle.objects.create(
            owner=owner,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )
        self.client.force_login(other_user)

        response = self.client.get(reverse("vehicle_detail", args=[vehicle.pk]))

        self.assertEqual(response.status_code, 404)

    def test_vehicle_detail_renders_service_history(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=51000,
        )
        log = ServiceLog.objects.create(
            vehicle=vehicle,
            service_type="oil",
            date=date(2024, 2, 1),
            mileage=51000,
            cost="30.00",
            notes="Synthetic oil",
        )

        response = self.client.get(reverse("vehicle_detail", args=[vehicle.pk]))

        self.assertContains(response, "Oil change")
        self.assertContains(response, "Synthetic oil")
        self.assertContains(response, "No modifications logged yet.")
        self.assertContains(response, reverse("service_edit", args=[log.pk]))
        self.assertContains(response, reverse("service_delete", args=[log.pk]))

    def test_vehicle_detail_provides_modifications(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=51000,
        )
        ServiceLog.objects.create(
            vehicle=vehicle,
            service_type="oil",
            date=date(2024, 1, 1),
            mileage=50000,
            cost="30.00",
        )
        modification = Modification.objects.create(
            vehicle=vehicle,
            name="Performance exhaust",
            category="exhaust",
            date_installed=date(2024, 2, 1),
            cost="500.00",
        )

        response = self.client.get(reverse("vehicle_detail", args=[vehicle.pk]))

        self.assertIn(modification, response.context["mods"])
        self.assertContains(response, "Performance exhaust")
        self.assertContains(response, "Exhaust")
        self.assertContains(response, "Log maintenance")
        self.assertContains(response, "Log modification")
        self.assertEqual(response.context["service_total"], Decimal("30.00"))
        self.assertEqual(response.context["mod_total"], Decimal("500.00"))
        self.assertEqual(response.context["grand_total"], Decimal("530.00"))
        self.assertEqual(vehicle.total_spent(), Decimal("530.00"))
        self.assertContains(response, "$30.00")
        self.assertContains(response, "$500.00")
        self.assertContains(response, "$530.00")
        self.assertContains(response, reverse("modification_edit", args=[modification.pk]))
        self.assertContains(response, reverse("modification_delete", args=[modification.pk]))

    def test_service_form_renders_for_vehicle_owner(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )

        response = self.client.get(reverse("service_create", args=[vehicle.pk]))

        self.assertContains(response, "Save log entry")

    def test_modification_form_renders_for_vehicle_owner(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )

        response = self.client.get(reverse("modification_create", args=[vehicle.pk]))

        self.assertContains(response, "Save modification")

    def test_modification_create_saves_for_vehicle_owner(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )

        response = self.client.post(
            reverse("modification_create", args=[vehicle.pk]),
            {
                "name": "Performance exhaust",
                "category": "exhaust",
                "date_installed": date.today().isoformat(),
                "cost": "500.00",
                "notes": "",
            },
        )

        self.assertRedirects(
            response,
            reverse("vehicle_detail", args=[vehicle.pk]),
            fetch_redirect_response=False,
        )
        self.assertEqual(vehicle.modifications.get().name, "Performance exhaust")

    def test_modification_create_is_scoped_to_vehicle_owner(self):
        owner = User.objects.create_user(username="owner", password="test-password")
        other_user = User.objects.create_user(
            username="other", password="test-password"
        )
        vehicle = Vehicle.objects.create(
            owner=owner,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )
        self.client.force_login(other_user)

        response = self.client.get(reverse("modification_create", args=[vehicle.pk]))

        self.assertEqual(response.status_code, 404)

    def test_modification_edit_updates_existing_modification(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )
        modification = Modification.objects.create(
            vehicle=vehicle,
            name="Old exhaust",
            category="exhaust",
            date_installed=date(2024, 1, 1),
            cost="400.00",
        )

        get_response = self.client.get(
            reverse("modification_edit", args=[modification.pk])
        )
        self.assertContains(get_response, "Edit modification")

        response = self.client.post(
            reverse("modification_edit", args=[modification.pk]),
            {
                "name": "Performance exhaust",
                "category": "exhaust",
                "date_installed": date.today().isoformat(),
                "cost": "500.00",
                "notes": "Updated",
            },
        )

        self.assertRedirects(
            response,
            reverse("vehicle_detail", args=[vehicle.pk]),
            fetch_redirect_response=False,
        )
        modification.refresh_from_db()
        self.assertEqual(modification.name, "Performance exhaust")
        self.assertEqual(modification.cost, Decimal("500.00"))

    def test_modification_delete_requires_post_confirmation(self):
        user = User.objects.create_user(username="driver", password="test-password")
        self.client.force_login(user)
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )
        modification = Modification.objects.create(
            vehicle=vehicle,
            name="Performance exhaust",
            category="exhaust",
            date_installed=date(2024, 1, 1),
            cost="500.00",
        )

        get_response = self.client.get(
            reverse("modification_delete", args=[modification.pk])
        )
        self.assertContains(get_response, "Delete this entry?")
        self.assertTrue(Modification.objects.filter(pk=modification.pk).exists())

        response = self.client.post(
            reverse("modification_delete", args=[modification.pk])
        )

        self.assertRedirects(
            response,
            reverse("vehicle_detail", args=[vehicle.pk]),
            fetch_redirect_response=False,
        )
        self.assertFalse(Modification.objects.filter(pk=modification.pk).exists())

    def test_modification_edit_and_delete_are_scoped_to_vehicle_owner(self):
        owner = User.objects.create_user(username="owner", password="test-password")
        other_user = User.objects.create_user(
            username="other", password="test-password"
        )
        vehicle = Vehicle.objects.create(
            owner=owner,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=50000,
        )
        modification = Modification.objects.create(
            vehicle=vehicle,
            name="Performance exhaust",
            category="exhaust",
            date_installed=date(2024, 1, 1),
            cost="500.00",
        )
        self.client.force_login(other_user)

        for route_name in ("modification_edit", "modification_delete"):
            with self.subTest(route=route_name):
                response = self.client.get(
                    reverse(route_name, args=[modification.pk])
                )
                self.assertEqual(response.status_code, 404)
