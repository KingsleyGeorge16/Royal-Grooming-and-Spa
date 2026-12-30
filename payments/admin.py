from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import Payment


@admin.register(Payment)
class Payment(ModelAdmin):

    list_display = (
        'appointment',
        'amount',
        'method',
        'status',
        'transaction_reference',
        'created_at',
        'paid_at',
    )

    list_filter = (
        'status',
        'method',
        'created_at',
    )

    search_fields = (
        'appointment__customer_name',
        'transaction_reference',
    )