from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User, StaffProfile


@admin.register(User)
class CustomUserAdmin(UserAdmin):

    list_display = (
        'username',
        'email',
        'first_name',
        'last_name',
        'role',
        'is_active',
        'must_change_password',
    )

    list_filter = (
        'role',
        'is_active',
        'must_change_password',
    )

    search_fields = (
        'username',
        'email',
        'first_name',
        'last_name',
        'phone_number',
    )

    fieldsets = UserAdmin.fieldsets + (
        (
            'Salon Information',
            {
                'fields': (
                    'role',
                    'phone_number',
                    'must_change_password',
                    'is_active_staff',
                )
            }
        ),
    )


@admin.register(StaffProfile)
class StaffProfileAdmin(admin.ModelAdmin):

    list_display = (
        'user',
        'job_title',
        'years_of_experience',
        'is_available',
        'show_on_website',
    )

    list_filter = (
        'is_available',
        'show_on_website',
    )

    search_fields = (
        'user__first_name',
        'user__last_name',
        'user__username',
        'job_title',
    )