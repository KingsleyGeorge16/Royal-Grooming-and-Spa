from django.db import models
import secrets
import string

def generate_transaction_reference():
    characters = string.ascii_uppercase + string.digits

    return 'RGS-' + ''.join(
        secrets.choice(characters) for _ in range(8)
    )

class Payment(models.Model):

    class Status(models.TextChoices):
        UNPAID = 'UNPAID', 'Unpaid'
        PENDING = 'PENDING', 'Pending'
        PAID = 'PAID', 'Paid'
        FAILED = 'FAILED', 'Failed'
        REFUNDED = 'REFUNDED', 'Refunded'

    appointment = models.OneToOneField(
        'appointments.Appointment',
        on_delete=models.PROTECT,
        related_name='payment'
    )

    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2
    )

    method = models.CharField(
        max_length=30
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.UNPAID
    )

    transaction_reference = models.CharField(
        max_length=20,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    paid_at = models.DateTimeField(
        null=True,
        blank=True
    )

    def __str__(self):
        return (
            f'{self.appointment.customer_name} - '
            f'{self.amount}'
        )
    
    def save(self, *args, **kwargs):

        if not self.transaction_reference:
            reference = generate_transaction_reference()

            while Payment.objects.filter(
                transaction_reference=reference
            ).exists():
                reference = generate_transaction_reference()

            self.transaction_reference = reference

        super().save(*args, **kwargs)