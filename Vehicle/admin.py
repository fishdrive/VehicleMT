from django.contrib import admin

from .models import FuelLog, Modification, ServiceLog, Vehicle

admin.site.register([Vehicle, ServiceLog, Modification])
admin.site.register(FuelLog)
