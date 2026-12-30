from django.db import models


class Customer(models.Model):

    full_name = models.CharField(max_length=150)

    email = models.EmailField()

    phone_number = models.CharField(max_length=30)

    created_at = models.DateTimeField(auto_now_add=True)

    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.full_name