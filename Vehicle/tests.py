from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .forms import FuelLogForm, ModificationForm, ServiceLogForm, VehicleForm
from .models import FuelLog, Modification, ServiceLog, Vehicle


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

    def test_fuel_log_form_rejects_future_date(self):
        form = FuelLogForm(
            data={
                "date": (date.today() + timedelta(days=1)).isoformat(),
                "mileage": 60000,
                "gallons": "12.500",
                "total_cost": "45.00",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors["date"], ["Date can't be in the future."])

    def test_fuel_log_form_requires_higher_mileage_than_previous_fillup(self):
        user = User.objects.create_user(username="driver", password="test-password")
        vehicle = Vehicle.objects.create(
            owner=user,
            year=2020,
            make="Toyota",
            model="Camry",
            current_mileage=55000,
        )
        FuelLog.objects.create(
            vehicle=vehicle,
            date=date.today() - timedelta(days=30),
            mileage=55000,
            gallons="12.500",
            total_cost="45.00",
        )
        form = FuelLogForm(
            data={
                "date": date.today().isoformat(),
                "mileage": 55000,
                "gallons": "12.500",
                "total_cost": "",
            },
            vehicle=vehicle,
        )

        self.assertFalse(form.is_valid())
        self.assertEqual(
            form.errors["mileage"],
            ["Odometer must be higher than 55,000 mi, your previous fill-up."],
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
        self.assertContains(response, "Log fill-up")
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


class BaseTestCase(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user("alice", password="pass12345")
        self.bob = User.objects.create_user("bob", password="pass12345")
        self.car = Vehicle.objects.create(
            owner=self.alice,
            year=2019,
            make="Subaru",
            model="WRX",
            current_mileage=60000,
        )
        self.log = ServiceLog.objects.create(
            vehicle=self.car,
            service_type="oil",
            date=date.today() - timedelta(days=30),
            mileage=55000,
            cost=50,
        )
        self.mod = Modification.objects.create(
            vehicle=self.car,
            name="Tune",
            category="engine",
            date_installed=date.today() - timedelta(days=10),
            cost=650,
        )


class PermissionTests(BaseTestCase):
    def test_login_required(self):
        response = self.client.get(reverse("vehicle_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("login", response.url)

    def test_other_user_cannot_view_vehicle(self):
        self.client.login(username="bob", password="pass12345")
        response = self.client.get(reverse("vehicle_detail", args=[self.car.pk]))
        self.assertEqual(response.status_code, 404)

    def test_other_user_cannot_edit_log(self):
        self.client.login(username="bob", password="pass12345")
        response = self.client.get(reverse("service_edit", args=[self.log.pk]))
        self.assertEqual(response.status_code, 404)

    def test_other_user_cannot_delete_mod(self):
        self.client.login(username="bob", password="pass12345")
        response = self.client.post(
            reverse("modification_delete", args=[self.mod.pk])
        )
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Modification.objects.filter(pk=self.mod.pk).exists())

    def test_owner_can_view_vehicle(self):
        self.client.login(username="alice", password="pass12345")
        response = self.client.get(reverse("vehicle_detail", args=[self.car.pk]))
        self.assertEqual(response.status_code, 200)

    def test_other_user_cannot_edit_vehicle(self):
        self.client.login(username="bob", password="pass12345")
        response = self.client.get(reverse("vehicle_edit", args=[self.car.pk]))
        self.assertEqual(response.status_code, 404)

    def test_other_user_cannot_delete_vehicle(self):
        self.client.login(username="bob", password="pass12345")
        response = self.client.post(reverse("vehicle_delete", args=[self.car.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Vehicle.objects.filter(pk=self.car.pk).exists())


class ValidationTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.client.login(username="alice", password="pass12345")
        self.url = reverse("service_create", args=[self.car.pk])

    def post_log(self, **overrides):
        data = {
            "service_type": "oil",
            "date": date.today().isoformat(),
            "mileage": 60000,
            "cost": "45.00",
            "notes": "",
        }
        data.update(overrides)
        return self.client.post(self.url, data)

    def test_valid_log_saves_and_updates_mileage(self):
        response = self.post_log(mileage=61000)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(ServiceLog.objects.count(), 2)
        self.car.refresh_from_db()
        self.assertEqual(self.car.current_mileage, 61000)

    def test_mileage_lower_than_previous_is_rejected(self):
        response = self.post_log(mileage=50000)
        self.assertEqual(response.status_code, 200)
        self.assertIn("mileage", response.context["form"].errors)
        self.assertEqual(ServiceLog.objects.count(), 1)

    def test_future_date_is_rejected(self):
        future = (date.today() + timedelta(days=5)).isoformat()
        response = self.post_log(date=future)
        self.assertIn("date", response.context["form"].errors)
        self.assertEqual(ServiceLog.objects.count(), 1)

    def test_negative_cost_is_rejected(self):
        response = self.post_log(cost="-10")
        self.assertIn("cost", response.context["form"].errors)
        self.assertEqual(ServiceLog.objects.count(), 1)


class DashboardTests(BaseTestCase):
    def test_totals(self):
        self.client.login(username="alice", password="pass12345")
        response = self.client.get(reverse("vehicle_detail", args=[self.car.pk]))
        self.assertEqual(response.context["service_total"], 50)
        self.assertEqual(response.context["mod_total"], 650)
        self.assertEqual(response.context["grand_total"], 700)

    def test_totals_for_empty_vehicle(self):
        empty = Vehicle.objects.create(
            owner=self.alice,
            year=2020,
            make="Honda",
            model="Civic",
            current_mileage=1000,
        )
        self.client.login(username="alice", password="pass12345")
        response = self.client.get(reverse("vehicle_detail", args=[empty.pk]))
        self.assertEqual(response.context["grand_total"], 0)


class FuelLogTests(BaseTestCase):
    def test_fuel_form_renders(self):
        self.client.login(username="alice", password="pass12345")

        response = self.client.get(reverse("fuel_create", args=[self.car.pk]))

        self.assertContains(response, "Log a fill-up")
        self.assertContains(response, "Save fill-up")

    def test_empty_fuel_stats_shows_mpg_guidance(self):
        self.client.login(username="alice", password="pass12345")

        response = self.client.get(reverse("vehicle_detail", args=[self.car.pk]))

        self.assertIsNone(response.context["avg_mpg"])
        self.assertContains(response, "Log at least two fill-ups to see your MPG.")

    def test_vehicle_detail_limits_fuel_rows_to_ten(self):
        self.client.login(username="alice", password="pass12345")
        today = date.today()
        for days_ago in range(12):
            FuelLog.objects.create(
                vehicle=self.car,
                date=today - timedelta(days=11 - days_ago),
                mileage=60000 + (days_ago * 100),
                gallons="10.000",
            )

        response = self.client.get(reverse("vehicle_detail", args=[self.car.pk]))

        rows = response.context["fuel_rows"]
        self.assertEqual(len(rows), 10)
        self.assertEqual(rows[0]["log"].mileage, 61100)

    def test_fuel_stats_calculates_per_fill_and_average_mpg(self):
        self.client.login(username="alice", password="pass12345")
        today = date.today()
        FuelLog.objects.create(
            vehicle=self.car,
            date=today - timedelta(days=20),
            mileage=40000,
            gallons="10.000",
            total_cost="35.00",
        )
        FuelLog.objects.create(
            vehicle=self.car,
            date=today - timedelta(days=10),
            mileage=40200,
            gallons="10.000",
            total_cost="35.00",
        )
        FuelLog.objects.create(
            vehicle=self.car,
            date=today,
            mileage=40400,
            gallons="8.000",
            total_cost="30.00",
        )

        response = self.client.get(reverse("vehicle_detail", args=[self.car.pk]))

        rows = response.context["fuel_rows"]
        self.assertEqual(len(rows), 3)
        self.assertAlmostEqual(rows[0]["mpg"], 25.0)
        self.assertAlmostEqual(rows[1]["mpg"], 20.0)
        self.assertIsNone(rows[2]["mpg"])
        self.assertAlmostEqual(response.context["avg_mpg"], 400 / 18)
        self.assertContains(response, "22.2")
        self.assertContains(response, "Average MPG")
        self.assertContains(response, "First fill-up")

    def test_fuel_create_saves_fill_and_updates_vehicle_mileage(self):
        self.client.login(username="alice", password="pass12345")

        response = self.client.post(
            reverse("fuel_create", args=[self.car.pk]),
            {
                "date": date.today().isoformat(),
                "mileage": 61000,
                "gallons": "12.500",
                "total_cost": "45.00",
            },
        )

        self.assertRedirects(
            response,
            reverse("vehicle_detail", args=[self.car.pk]),
            fetch_redirect_response=False,
        )
        self.assertEqual(self.car.fuel_logs.get().mileage, 61000)
        self.car.refresh_from_db()
        self.assertEqual(self.car.current_mileage, 61000)

    def test_fuel_delete_removes_fill(self):
        self.client.login(username="alice", password="pass12345")
        fill = FuelLog.objects.create(
            vehicle=self.car,
            date=date.today(),
            mileage=60000,
            gallons="12.500",
        )

        response = self.client.post(reverse("fuel_delete", args=[fill.pk]))

        self.assertRedirects(
            response,
            reverse("vehicle_detail", args=[self.car.pk]),
            fetch_redirect_response=False,
        )
        self.assertFalse(FuelLog.objects.filter(pk=fill.pk).exists())

    def test_other_user_cannot_delete_fuel_log(self):
        fill = FuelLog.objects.create(
            vehicle=self.car,
            date=date.today(),
            mileage=60000,
            gallons="12.500",
        )
        self.client.login(username="bob", password="pass12345")

        response = self.client.post(reverse("fuel_delete", args=[fill.pk]))

        self.assertEqual(response.status_code, 404)
        self.assertTrue(FuelLog.objects.filter(pk=fill.pk).exists())


class FuelTests(BaseTestCase):
    def setUp(self):
        super().setUp()
        self.client.login(username="alice", password="pass12345")
        self.url = reverse("fuel_create", args=[self.car.pk])

    def post_fill(self, mileage, gallons, days_ago=0):
        return self.client.post(
            self.url,
            {
                "date": (date.today() - timedelta(days=days_ago)).isoformat(),
                "mileage": mileage,
                "gallons": gallons,
                "total_cost": "",
            },
        )

    def test_mpg_calculation(self):
        self.post_fill(61000, "10", days_ago=10)
        self.post_fill(61300, "10", days_ago=1)
        response = self.client.get(reverse("vehicle_detail", args=[self.car.pk]))
        self.assertAlmostEqual(response.context["avg_mpg"], 30.0)

    def test_odometer_must_increase(self):
        self.post_fill(61000, "10", days_ago=10)
        response = self.post_fill(60500, "10", days_ago=1)
        self.assertIn("mileage", response.context["form"].errors)
        self.assertEqual(FuelLog.objects.count(), 1)

    def test_other_user_cannot_delete_fill(self):
        fill = FuelLog.objects.create(
            vehicle=self.car,
            date=date.today(),
            mileage=61000,
            gallons=10,
        )
        self.client.login(username="bob", password="pass12345")
        response = self.client.post(reverse("fuel_delete", args=[fill.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(FuelLog.objects.filter(pk=fill.pk).exists())
