from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .models import Notification


@login_required
def notification_list(request):
    notifications = Notification.objects.filter(
        recipient=request.user
    ).select_related(
        'appointment',
        'appointment__service',
        'community_post',
        'community_post__service',
    ).order_by('-created_at')

    unread_count = notifications.filter(is_read=False).count()
    read_count = notifications.filter(is_read=True).count()

    context = {
        'notifications': notifications,
        'unread_count': unread_count,
        'read_count': read_count,
    }

    return render(request, 'notifications/notification_list.html', context)



@login_required
def mark_notification_read(request, notification_id):
    notification = get_object_or_404(
        Notification,
        id=notification_id,
        recipient=request.user,
    )

    notification.is_read = True
    notification.save(update_fields=['is_read'])

    # Community review notification
    if notification.community_post_id:
        return redirect(
            'review_detail',
            review_id=notification.community_post_id
        )

    # Appointment notification
    if notification.appointment_id:
        return redirect(
            'staff_appointment_detail',
            appointment_id=notification.appointment_id
        )

    return redirect('notification_list')



@login_required
def mark_all_notifications_read(request):

    Notification.objects.filter(
        recipient=request.user,
        is_read=False,
    ).update(
        is_read=True
    )

    return redirect('notification_list')