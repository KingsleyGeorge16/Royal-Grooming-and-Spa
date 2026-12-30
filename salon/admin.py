from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import (
    SalonInformation,
    ServiceCategory,
    Service,
    GalleryImage,
    StaffSchedule,
)


@admin.register(SalonInformation)
class SalonInformation(ModelAdmin):
    list_display = (
        'name',
        'phone_number',
        'email',
        'is_active',
    )


@admin.register(ServiceCategory)
class ServiceCategory(ModelAdmin):
    list_display = (
        'name',
        'is_active',
    )


@admin.register(Service)
class Service(ModelAdmin):
    list_display = (
        'name',
        'category',
        'price',
        'duration_minutes',
        'is_active',
    )

    list_filter = (
        'category',
        'is_active',
    )

    search_fields = (
        'name',
        'description',
    )


@admin.register(GalleryImage)
class GalleryImage(ModelAdmin):
    list_display = (
        'title',
        'category',
        'is_featured',
        'is_active',
        'created_at',
    )

    list_filter = (
        'category',
        'is_featured',
        'is_active',
    )


@admin.register(StaffSchedule)
class StaffSchedule(ModelAdmin):
    list_display = (
        'staff',
        'day_of_week',
        'start_time',
        'end_time',
        'is_day_off',
    )

    list_filter = (
        'day_of_week',
        'is_day_off',
    )