from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import render, redirect

from .forms import VehicleForm


def signup(request):
    form = UserCreationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        login(request, form.save())
        return redirect("vehicle_list")
    return render(request, "registration/signup.html", {"form": form})


@login_required
def vehicle_list(request):
    vehicles = request.user.vehicles.all()
    return render(request, "garage/vehicle_list.html", {"vehicles": vehicles})


@login_required
def vehicle_create(request):
    form = VehicleForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        vehicle = form.save(commit=False)
        vehicle.owner = request.user
        vehicle.save()
        return redirect("vehicle_list")
    return render(request, "garage/vehicle_form.html", {"form": form})
