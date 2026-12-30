from .models import Notification

def create_notification(
    recipient,
    notification_type,
    title,
    message,
    appointment=None,
):
    return Notification.objects.create(
        recipient=recipient,
        notification_type=notification_type,
        title=title,
        message=message,
        appointment=appointment,
    )


def create_appointment_notification(
    recipient,
    title,
    message,
    appointment,
):
    return create_notification(
        recipient=recipient,
        notification_type=Notification.NotificationType.APPOINTMENT,
        title=title,
        message=message,
        appointment=appointment,
    )