from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import Appointment


@admin.register(Appointment)
class Appointment(ModelAdmin):

    list_display = (
        'customer_name',
        'service',
        'staff',
        'appointment_date',
        'start_time',
        'status',
        'location',
        'payment_method',
        'payment_status',
    )

    list_filter = (
        'status',
        'location',
        'payment_method',
        'payment_status',
        'appointment_date',
    )

    search_fields = (
        'customer_name',
        'customer_email',
        'customer_phone',
        'staff__user__first_name',
        'staff__user__last_name',
    )

    date_hierarchy = 'appointment_date'