from django.contrib import admin

from .models import Modification, ServiceLog, Vehicle

admin.site.register([Vehicle, ServiceLog, Modification])
