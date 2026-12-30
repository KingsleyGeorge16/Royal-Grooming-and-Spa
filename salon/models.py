from django.db import models
from accounts.models import StaffProfile


class SalonInformation(models.Model):

    name = models.CharField(
        max_length=200
    )

    tagline = models.CharField(
        max_length=255,
        blank=True
    )

    description = models.TextField(
        blank=True
    )

    address = models.TextField(
        blank=True
    )

    phone_number = models.CharField(
        max_length=30,
        blank=True
    )

    email = models.EmailField(
        blank=True
    )

    opening_time = models.TimeField(
        null=True,
        blank=True
    )

    closing_time = models.TimeField(
        null=True,
        blank=True
    )

    logo = models.ImageField(
        upload_to='salon/',
        blank=True,
        null=True
    )

    hero_image = models.ImageField(
        upload_to='salon/',
        blank=True,
        null=True
    )

    about_image = models.ImageField(
        upload_to='salon/',
        blank=True,
        null=True
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return self.name


class ServiceCategory(models.Model):

    class StaffRole(models.TextChoices):
        BARBER = 'BARBER', 'Barber'
        SPA_ATTENDANT = 'SPA_ATTENDANT', 'Spa Attendant'

    name = models.CharField(
        max_length=100,
        unique=True
    )

    description = models.TextField(
        blank=True
    )

    staff_role = models.CharField(
        max_length=30,
        choices=StaffRole.choices,
        default=StaffRole.BARBER
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return self.name
    
    class Meta:
        verbose_name_plural = 'Service categories'


class Service(models.Model):

    category = models.ForeignKey(
        ServiceCategory,
        on_delete=models.CASCADE,
        related_name='services'
    )

    name = models.CharField(
        max_length=150
    )

    description = models.TextField(
        blank=True
    )

    price = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    duration_minutes = models.PositiveIntegerField(
        default=30
    )

    image = models.ImageField(
        upload_to='services/',
        blank=True,
        null=True
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    updated_at = models.DateTimeField(
        auto_now=True
    )

    def __str__(self):
        return self.name


class GalleryImage(models.Model):

    title = models.CharField(
        max_length=150,
        blank=True
    )

    image = models.ImageField(
        upload_to='gallery/'
    )

    description = models.TextField(
        blank=True
    )

    category = models.ForeignKey(
        ServiceCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='gallery_images'
    )

    is_featured = models.BooleanField(
        default=False
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return self.title or f'Gallery Image #{self.pk}'
    

class StaffSchedule(models.Model):

    class WeekDay(models.IntegerChoices):
        MONDAY = 0, 'Monday'
        TUESDAY = 1, 'Tuesday'
        WEDNESDAY = 2, 'Wednesday'
        THURSDAY = 3, 'Thursday'
        FRIDAY = 4, 'Friday'
        SATURDAY = 5, 'Saturday'
        SUNDAY = 6, 'Sunday'

    staff = models.ForeignKey(
        StaffProfile,
        on_delete=models.CASCADE,
        related_name='schedules',
        blank=True, null=True
    )

    day_of_week = models.IntegerField(
        choices=WeekDay.choices,
        blank=True, null=True
    )

    start_time = models.TimeField(blank=True, null=True)

    end_time = models.TimeField(blank=True, null=True)

    is_day_off = models.BooleanField(
        default=False
    )

    class Meta:
        ordering = ['day_of_week', 'start_time']
        unique_together = [
            'staff',
            'day_of_week'
        ]

    def __str__(self):
        return (
            f'{self.staff} - '
            f'{self.get_day_of_week_display()}'
        )
    

