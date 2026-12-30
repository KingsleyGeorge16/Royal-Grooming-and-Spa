from django.core.exceptions import ValidationError
from django.utils import timezone

from .models import Appointment
from notifications.utils import create_appointment_notification


VALID_STATUS_TRANSITIONS = {
    Appointment.Status.PENDING: {
        Appointment.Status.CONFIRMED,
        Appointment.Status.CANCELLED,
        Appointment.Status.NO_SHOW,
    },

    Appointment.Status.CONFIRMED: {
        Appointment.Status.IN_PROGRESS,
        Appointment.Status.CANCELLED,
        Appointment.Status.NO_SHOW,
    },

    Appointment.Status.IN_PROGRESS: {
        Appointment.Status.COMPLETED,
    },

    Appointment.Status.COMPLETED: set(),
    Appointment.Status.CANCELLED: set(),
    Appointment.Status.NO_SHOW: set(),
}


def change_appointment_status(appointment, new_status):

    current_status = appointment.status

    if current_status == new_status:
        return appointment

    valid_statuses = {
        value
        for value, label in Appointment.Status.choices
    }

    if new_status not in valid_statuses:
        raise ValidationError(
            'Invalid appointment status.'
        )

    allowed_transitions = VALID_STATUS_TRANSITIONS.get(
        current_status,
        set()
    )

    if new_status not in allowed_transitions:

        current_label = appointment.get_status_display()

        new_label = dict(
            Appointment.Status.choices
        ).get(
            new_status,
            new_status
        )

        raise ValidationError(
            f'An appointment cannot be changed from '
            f'{current_label} to {new_label}.'
        )

    if new_status == Appointment.Status.COMPLETED:
        appointment.completed_at = timezone.now()

    appointment.status = new_status

    update_fields = [
        'status',
        'updated_at',
    ]

    if new_status == Appointment.Status.COMPLETED:
        update_fields.append('completed_at')

    appointment.save(
        update_fields=update_fields
    )

    # -------------------------------------------------
    # CREATE STAFF NOTIFICATION
    # -------------------------------------------------

    if appointment.staff and appointment.staff.user:

        customer_name = appointment.customer_name
        service_name = appointment.service.name

        status_messages = {

            Appointment.Status.CONFIRMED: (
                'Appointment Confirmed',
                f'{customer_name}\'s {service_name} appointment '
                f'has been confirmed.'
            ),

            Appointment.Status.IN_PROGRESS: (
                'Appointment Started',
                f'{customer_name}\'s {service_name} appointment '
                f'is now in progress.'
            ),

            Appointment.Status.COMPLETED: (
                'Appointment Completed',
                f'{customer_name}\'s {service_name} appointment '
                f'has been completed.'
            ),

            Appointment.Status.CANCELLED: (
                'Appointment Cancelled',
                f'{customer_name}\'s {service_name} appointment '
                f'has been cancelled.'
            ),

            Appointment.Status.NO_SHOW: (
                'Customer No-Show',
                f'{customer_name} did not show up for their '
                f'{service_name} appointment.'
            ),
        }

        notification_data = status_messages.get(
            new_status
        )

        if notification_data:

            title, message = notification_data

            create_appointment_notification(
                recipient=appointment.staff.user,
                title=title,
                message=message,
                appointment=appointment,
            )

    return appointment


def get_allowed_next_statuses(appointment):
    """
    Return the statuses that the appointment can
    legally move to from its current status.
    """

    current_status = appointment.status

    allowed_statuses = VALID_STATUS_TRANSITIONS.get(
        current_status,
        set()
    )

    status_map = dict(
        Appointment.Status.choices
    )

    return [
        (status, status_map[status])
        for status in allowed_statuses
    ]
