from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):

    class Role(models.TextChoices):
        OWNER = 'OWNER', 'Owner'
        ADMIN = 'ADMIN', 'Admin'
        BARBER = 'BARBER', 'Barber'
        SPA_ATTENDANT = 'SPA_ATTENDANT', 'Spa Attendant'
        RECEPTIONIST = 'RECEPTIONIST', 'Receptionist'
        OTHER_STAFF = 'OTHER_STAFF', 'Other Staff'

    role = models.CharField(
        max_length=30,
        choices=Role.choices,
        default=Role.OTHER_STAFF
    )

    phone_number = models.CharField(
        max_length=20,
        blank=True
    )

    must_change_password = models.BooleanField(
        default=False
    )

    is_active_staff = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def is_owner(self):
        return self.role == self.Role.OWNER

    def is_admin(self):
        return self.role in [
            self.Role.OWNER,
            self.Role.ADMIN
        ]

    def is_staff_member(self):
        return self.role in [
            self.Role.BARBER,
            self.Role.SPA_ATTENDANT,
            self.Role.RECEPTIONIST,
            self.Role.OTHER_STAFF
        ]

    def __str__(self):
        return self.get_full_name() or self.username
    

class StaffProfile(models.Model):

    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='staff_profile'
    )

    profile_photo = models.ImageField(
        upload_to='staff/',
        blank=True,
        null=True
    )

    job_title = models.CharField(
        max_length=100,
        blank=True
    )

    bio = models.TextField(
        blank=True
    )

    years_of_experience = models.PositiveIntegerField(
        default=0
    )

    specialization = models.CharField(
        max_length=255,
        blank=True
    )

    is_available = models.BooleanField(
        default=True
    )

    show_on_website = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return self.user.get_full_name() or self.user.username