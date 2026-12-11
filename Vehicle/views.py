from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import get_object_or_404, redirect, render
from django.db.models import Sum

from .forms import FuelLogForm, ModificationForm, ServiceLogForm, VehicleForm
from .models import FuelLog, Modification, ServiceLog, Vehicle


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


def fuel_stats(vehicle):
    logs = list(vehicle.fuel_logs.order_by("date", "mileage"))
    rows, prev = [], None
    for log in logs:
        mpg = None
        if prev is not None:
            miles = log.mileage - prev.mileage
            if miles > 0 and log.gallons > 0:
                mpg = miles / float(log.gallons)
        rows.append({"log": log, "mpg": mpg})
        prev = log
    avg = None
    if len(logs) >= 2:
        miles = logs[-1].mileage - logs[0].mileage
        gallons = sum(float(log.gallons) for log in logs[1:])
        if miles > 0 and gallons > 0:
            avg = miles / gallons
    rows.reverse()
    return rows, avg


@login_required
def vehicle_detail(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk, owner=request.user)
    logs = vehicle.service_logs.all()[:10]
    mods = vehicle.modifications.all()[:10]
    fuel_rows, avg_mpg = fuel_stats(vehicle)
    service_total = vehicle.service_logs.aggregate(total=Sum("cost"))["total"] or 0
    mod_total = vehicle.modifications.aggregate(total=Sum("cost"))["total"] or 0
    return render(
        request,
        "garage/vehicle_detail.html",
        {
            "vehicle": vehicle,
            "logs": logs,
            "mods": mods,
            "fuel_rows": fuel_rows[:10],
            "avg_mpg": avg_mpg,
            "service_total": service_total,
            "mod_total": mod_total,
            "grand_total": service_total + mod_total,
        },
    )


@login_required
def service_create(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk, owner=request.user)
    form = ServiceLogForm(request.POST or None, vehicle=vehicle)
    if request.method == "POST" and form.is_valid():
        log = form.save(commit=False)
        log.vehicle = vehicle
        log.save()
        if log.mileage > vehicle.current_mileage:
            vehicle.current_mileage = log.mileage
            vehicle.save()
        return redirect("vehicle_detail", pk=vehicle.pk)
    return render(
        request, "garage/service_form.html", {"form": form, "vehicle": vehicle}
    )


@login_required
def modification_create(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk, owner=request.user)
    form = ModificationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        modification = form.save(commit=False)
        modification.vehicle = vehicle
        modification.save()
        return redirect("vehicle_detail", pk=vehicle.pk)
    return render(
        request,
        "garage/modification_form.html",
        {"form": form, "vehicle": vehicle},
    )


@login_required
def service_edit(request, pk):
    log = get_object_or_404(ServiceLog, pk=pk, vehicle__owner=request.user)
    form = ServiceLogForm(request.POST or None, instance=log, vehicle=log.vehicle)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("vehicle_detail", pk=log.vehicle.pk)
    return render(
        request,
        "garage/service_form.html",
        {"form": form, "vehicle": log.vehicle, "title": "Edit log entry"},
    )


@login_required
def service_delete(request, pk):
    log = get_object_or_404(ServiceLog, pk=pk, vehicle__owner=request.user)
    vehicle_pk = log.vehicle.pk
    if request.method == "POST":
        log.delete()
        return redirect("vehicle_detail", pk=vehicle_pk)
    return render(
        request,
        "garage/confirm_delete.html",
        {
            "object": log,
            "cancel_url": "vehicle_detail",
            "cancel_pk": vehicle_pk,
        },
    )


@login_required
def modification_edit(request, pk):
    mod = get_object_or_404(Modification, pk=pk, vehicle__owner=request.user)
    form = ModificationForm(request.POST or None, instance=mod)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("vehicle_detail", pk=mod.vehicle.pk)
    return render(
        request,
        "garage/modification_form.html",
        {"form": form, "vehicle": mod.vehicle, "title": "Edit modification"},
    )


@login_required
def modification_delete(request, pk):
    mod = get_object_or_404(Modification, pk=pk, vehicle__owner=request.user)
    vehicle_pk = mod.vehicle.pk
    if request.method == "POST":
        mod.delete()
        return redirect("vehicle_detail", pk=vehicle_pk)
    return render(
        request,
        "garage/confirm_delete.html",
        {
            "object": mod,
            "cancel_url": "vehicle_detail",
            "cancel_pk": vehicle_pk,
        },
    )


@login_required
def fuel_create(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk, owner=request.user)
    form = FuelLogForm(request.POST or None, vehicle=vehicle)
    if request.method == "POST" and form.is_valid():
        fill = form.save(commit=False)
        fill.vehicle = vehicle
        fill.save()
        if fill.mileage > vehicle.current_mileage:
            vehicle.current_mileage = fill.mileage
            vehicle.save()
        return redirect("vehicle_detail", pk=vehicle.pk)
    return render(
        request, "garage/fuel_form.html", {"form": form, "vehicle": vehicle}
    )


@login_required
def fuel_delete(request, pk):
    fill = get_object_or_404(FuelLog, pk=pk, vehicle__owner=request.user)
    vehicle_pk = fill.vehicle.pk
    if request.method == "POST":
        fill.delete()
        return redirect("vehicle_detail", pk=vehicle_pk)
    return render(
        request,
        "garage/confirm_delete.html",
        {
            "object": fill,
            "cancel_url": "vehicle_detail",
            "cancel_pk": vehicle_pk,
        },
    )


@login_required
def vehicle_edit(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk, owner=request.user)
    form = VehicleForm(request.POST or None, instance=vehicle)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("vehicle_detail", pk=vehicle.pk)
    return render(
        request,
        "garage/vehicle_form.html",
        {"form": form, "title": "Edit vehicle"},
    )


@login_required
def vehicle_delete(request, pk):
    vehicle = get_object_or_404(Vehicle, pk=pk, owner=request.user)
    if request.method == "POST":
        vehicle.delete()
        return redirect("vehicle_list")
    return render(
        request,
        "garage/confirm_delete.html",
        {
            "object": vehicle,
            "cancel_url": "vehicle_detail",
            "cancel_pk": vehicle.pk,
            "warning": "This also deletes all of its service logs and modifications.",
        },
    )
