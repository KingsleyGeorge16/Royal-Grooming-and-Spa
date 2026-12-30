from django.contrib import admin
from .models import Customer
from unfold.admin import ModelAdmin


@admin.register(Customer)
class CustomerAdmin(ModelAdmin):

    list_display = (
        'full_name',
        'email',
        'phone_number',
        'created_at',
    )

    search_fields = (
        'full_name',
        'email',
        'phone_number',
    )

    list_filter = (
        'created_at',
    )

    ordering = ('-created_at',)