from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.core.mail import send_mail
from django.db import transaction
from django.contrib.auth import get_user_model
from accounts.decorators import owner_required
from accounts.models import User, StaffProfile
from appointments.models import Appointment
from accounts.utils import (
    generate_temporary_password,
    generate_username,
)
from contact.models import ContactMessage
from django.views.decorators.http import require_POST
from django.utils import timezone

from salon.models import (
    Service,
    StaffSchedule,
    ServiceCategory,
    GalleryImage,
)
from community.models import CommunityPost
from notifications.models import Notification
from django.db.models import Sum, Count, Q
from django.db.models.functions import TruncMonth
from payments.models import Payment
from django.utils.dateparse import parse_date
from datetime import datetime, timedelta

from appointments.utils import is_staff_available
import csv
from django.http import HttpResponse

import calendar
from django.core.paginator import Paginator
from customers.models import Customer

# Staff(Owner's Access)
@owner_required

# Staff (Owner's Access)
@owner_required
def dashboard(request):

    total_staff = StaffProfile.objects.count()

    total_barbers = User.objects.filter(
        role=User.Role.BARBER,
        is_active=True
    ).count()

    total_spa_attendants = User.objects.filter(
        role=User.Role.SPA_ATTENDANT,
        is_active=True
    ).count()

    total_services = Service.objects.filter(
        is_active=True
    ).count()

    # Appointment statistics
    total_appointments = Appointment.objects.count()

    pending_appointments = Appointment.objects.filter(
        status=Appointment.Status.PENDING
    ).count()

    completed_appointments = Appointment.objects.filter(
        status=Appointment.Status.COMPLETED
    ).count()

    # Customer message statistics
    total_messages = ContactMessage.objects.count()

    unread_messages_count = ContactMessage.objects.filter(
        status=ContactMessage.Status.UNREAD
    ).count()

    read_messages_count = ContactMessage.objects.filter(
        status=ContactMessage.Status.READ
    ).count()

    replied_messages_count = ContactMessage.objects.filter(
        status=ContactMessage.Status.REPLIED
    ).count()

    # Customer review statistics
    review_queryset = CommunityPost.objects.filter(
        post_type=CommunityPost.PostType.REVIEW
    )

    total_reviews = review_queryset.count()

    pending_reviews_count = review_queryset.filter(
        status=CommunityPost.Status.PENDING
    ).count()

    approved_reviews_count = review_queryset.filter(
        status=CommunityPost.Status.APPROVED
    ).count()

    featured_reviews_count = review_queryset.filter(
        status=CommunityPost.Status.APPROVED,
        is_featured=True
    ).count()

    # Notification statistics for the logged-in owner
    notification_queryset = Notification.objects.filter(
        recipient=request.user
    )

    total_notifications = notification_queryset.count()

    unread_notifications_count = notification_queryset.filter(
        is_read=False
    ).count()

    # Today's appointments
    today = timezone.localdate()

    today_appointments = Appointment.objects.select_related(
        'service'
    ).filter(
        appointment_date=today
    ).order_by(
        'start_time'
    )

    # Recent activity
    recent_appointments = Appointment.objects.select_related(
        'service'
    ).order_by('-created_at')[:5]
    

    recent_reviews = CommunityPost.objects.filter(
        post_type=CommunityPost.PostType.REVIEW
    ).select_related(
        'service'
    ).order_by('-created_at')[:5]

    recent_messages = ContactMessage.objects.order_by(
        '-created_at'
    )[:5]

    recent_notifications = Notification.objects.filter(
        recipient=request.user
    ).order_by('-created_at')[:5]

    total_revenue = Appointment.objects.filter(
        status=Appointment.Status.COMPLETED
    ).aggregate(
        total=Sum('price')
    )['total'] or 0

    context = {
        'total_staff': total_staff,
        'total_barbers': total_barbers,
        'total_spa_attendants': total_spa_attendants,
        'total_services': total_services,

        'total_appointments': total_appointments,
        'pending_appointments': pending_appointments,
        'completed_appointments': completed_appointments,

        'total_messages': total_messages,
        'unread_messages_count': unread_messages_count,
        'read_messages_count': read_messages_count,
        'replied_messages_count': replied_messages_count,

        'total_reviews': total_reviews,
        'pending_reviews_count': pending_reviews_count,
        'approved_reviews_count': approved_reviews_count,
        'featured_reviews_count': featured_reviews_count,

        'total_notifications': total_notifications,
        'unread_notifications_count': unread_notifications_count,

        'today_appointments': today_appointments,
        'today': today,
        'recent_appointments': recent_appointments,
        'recent_reviews': recent_reviews,
        'recent_messages': recent_messages,
        'recent_notifications': recent_notifications,

        'total_revenue': total_revenue,
    }

    return render(
        request,
        'admin_panel/dashboard.html',
        context
    )



# =========================================================
# CUSTOMER MESSAGE MANAGEMENT
# =========================================================

@owner_required
def contact_message_list(request):
    """
    Display all messages submitted through the public contact form.
    Supports filtering by message status.
    """

    messages_queryset = ContactMessage.objects.all().order_by(
        '-created_at'
    )

    selected_status = request.GET.get('status', '').upper()

    valid_statuses = [
        ContactMessage.Status.UNREAD,
        ContactMessage.Status.READ,
        ContactMessage.Status.REPLIED,
    ]

    if selected_status in valid_statuses:
        messages_queryset = messages_queryset.filter(
            status=selected_status
        )
    else:
        selected_status = ''

    context = {
        'customer_messages': messages_queryset,
        'selected_status': selected_status,
        'total_messages': ContactMessage.objects.count(),
        'unread_messages_count': ContactMessage.objects.filter(
            status=ContactMessage.Status.UNREAD
        ).count(),
        'read_messages_count': ContactMessage.objects.filter(
            status=ContactMessage.Status.READ
        ).count(),
        'replied_messages_count': ContactMessage.objects.filter(
            status=ContactMessage.Status.REPLIED
        ).count(),
    }

    return render(
        request,
        'admin_panel/contact_message_list.html',
        context
    )


@owner_required
def contact_message_detail(request, message_id):
    """
    Display the complete contents of a customer message.
    Automatically marks an unread message as read when opened.
    """

    customer_message = get_object_or_404(
        ContactMessage,
        id=message_id
    )

    if customer_message.status == ContactMessage.Status.UNREAD:
        customer_message.status = ContactMessage.Status.READ
        customer_message.save(
            update_fields=['status', 'updated_at']
        )

    return render(
        request,
        'admin_panel/contact_message_detail.html',
        {
            'customer_message': customer_message,
        }
    )


@owner_required
@require_POST
def contact_message_update_status(request, message_id):
    """
    Allow the owner to update a customer's message status.
    """

    customer_message = get_object_or_404(
        ContactMessage,
        id=message_id
    )

    new_status = request.POST.get('status', '').upper()

    valid_statuses = [
        ContactMessage.Status.UNREAD,
        ContactMessage.Status.READ,
        ContactMessage.Status.REPLIED,
    ]

    if new_status not in valid_statuses:
        messages.error(
            request,
            'Invalid message status selected.'
        )

        return redirect(
            'contact_message_detail',
            message_id=customer_message.id
        )

    customer_message.status = new_status
    customer_message.save(
        update_fields=['status', 'updated_at']
    )

    messages.success(
        request,
        'Customer message status updated successfully.'
    )

    return redirect(
        'contact_message_detail',
        message_id=customer_message.id
    )


@owner_required
@require_POST
def contact_message_delete(request, message_id):
    """
    Permanently delete a customer message.
    """

    customer_message = get_object_or_404(
        ContactMessage,
        id=message_id
    )

    customer_name = customer_message.name

    customer_message.delete()

    messages.success(
        request,
        f'Message from {customer_name} was deleted successfully.'
    )

    return redirect('contact_message_list')

# =========================================================
# REPLY TO CUSTOMER MESSAGE
# =========================================================

@owner_required
@require_POST
def contact_message_reply(request, message_id):

    customer_message = get_object_or_404(
        ContactMessage,
        id=message_id
    )

    reply_message = request.POST.get(
        'reply_message',
        ''
    ).strip()

    if not reply_message:
        messages.error(
            request,
            'Please enter a reply before sending.'
        )

        return redirect(
            'contact_message_detail',
            message_id=customer_message.id
        )

    email_subject = f"Re: {customer_message.subject}"

    try:
        sent = send_mail(
            subject=email_subject,
            message=reply_message,
            from_email=None,
            recipient_list=[customer_message.email],
            fail_silently=False,
        )

        if sent != 1:
            messages.error(
                request,
                'The email could not be sent. Please try again.'
            )

            return redirect(
                'contact_message_detail',
                message_id=customer_message.id
            )

    except Exception:
        messages.error(
            request,
            'Email delivery failed. Check your email configuration and try again.'
        )

        return redirect(
            'contact_message_detail',
            message_id=customer_message.id
        )

    # Save the reply only after successful email submission.
    customer_message.last_reply = reply_message
    customer_message.replied_at = timezone.now()
    customer_message.status = ContactMessage.Status.REPLIED

    customer_message.save(
        update_fields=[
            'last_reply',
            'replied_at',
            'status',
            'updated_at'
        ]
    )

    messages.success(
        request,
        f'Your reply was successfully sent to {customer_message.email}.'
    )

    return redirect(
        'contact_message_detail',
        message_id=customer_message.id
    )


@owner_required
@transaction.atomic
def staff_create(request):

    if request.method == 'POST':

        first_name = request.POST.get(
            'first_name',
            ''
        ).strip()

        last_name = request.POST.get(
            'last_name',
            ''
        ).strip()

        email = request.POST.get(
            'email',
            ''
        ).strip()

        phone_number = request.POST.get(
            'phone_number',
            ''
        ).strip()

        role = request.POST.get(
            'role',
            ''
        )

        job_title = request.POST.get(
            'job_title',
            ''
        ).strip()

        specialization = request.POST.get(
            'specialization',
            ''
        ).strip()

        years_of_experience = request.POST.get(
            'years_of_experience',
            0
        )

        profile_photo = request.FILES.get(
            'profile_photo'
        )

        if not first_name or not last_name:
            messages.error(
                request,
                'First name and last name are required.'
            )

            return render(
                request,
                'admin_panel/staff_create.html'
            )

        if not email:
            messages.error(
                request,
                'Email address is required.'
            )

            return render(
                request,
                'admin_panel/staff_create.html'
            )

        if role not in [
            User.Role.BARBER,
            User.Role.SPA_ATTENDANT,
            User.Role.RECEPTIONIST,
            User.Role.OTHER_STAFF,
            User.Role.ADMIN,
        ]:
            messages.error(
                request,
                'Please select a valid staff role.'
            )

            return render(
                request,
                'admin_panel/staff_create.html'
            )

        if User.objects.filter(
            email=email
        ).exists():

            messages.error(
                request,
                'A user with this email already exists.'
            )

            return render(
                request,
                'admin_panel/staff_create.html'
            )

        username = generate_username(
            first_name,
            last_name
        )

        temporary_password = (
            generate_temporary_password()
        )

        user = User.objects.create_user(
            username=username,
            email=email,
            password=temporary_password,
            first_name=first_name,
            last_name=last_name,
            phone_number=phone_number,
            role=role,
            must_change_password=True,
            is_active_staff=True,
        )

        StaffProfile.objects.create(
            user=user,
            profile_photo=profile_photo,
            job_title=job_title,
            specialization=specialization,
            years_of_experience=years_of_experience or 0,
        )

        send_mail(
            subject='Your Salon Staff Account',
            message=(
                f'Hello {first_name},\n\n'
                f'Your staff account has been created.\n\n'
                f'Username: {username}\n'
                f'Temporary Password: {temporary_password}\n\n'
                f'Please log in using these credentials. '
                f'You will be required to change your temporary '
                f'password after your first login.\n\n'
                f'Thank you.'
            ),
            from_email=None,
            recipient_list=[email],
            fail_silently=False,
        )

        messages.success(
            request,
            f'{first_name} {last_name} was created successfully.'
        )

        return redirect('staff_list')

    return render(
        request,
        'admin_panel/staff_create.html'
    )


@owner_required
def staff_list(request):

    staff = StaffProfile.objects.select_related(
        'user'
    ).order_by(
        'user__first_name',
        'user__last_name'
    )

    return render(
        request,
        'admin_panel/staff_list.html',
        {
            'staff': staff
        }
    )


@owner_required
def staff_detail(request, staff_id):

    staff = get_object_or_404(
        StaffProfile.objects.select_related('user'),
        id=staff_id
    )

    schedules = staff.schedules.all()

    return render(
        request,
        'admin_panel/staff_detail.html',
        {
            'staff': staff,
            'schedules': schedules,
        }
    )


User = get_user_model()

@owner_required
@transaction.atomic
def staff_edit(request, staff_id):

    staff = get_object_or_404(
        StaffProfile.objects.select_related('user'),
        id=staff_id
    )

    user = staff.user

    if request.method == 'POST':

        # -------------------------------------------------
        # Personal Information
        # -------------------------------------------------
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        email = request.POST.get('email', '').strip().lower()
        phone_number = request.POST.get('phone_number', '').strip()

        # -------------------------------------------------
        # Professional Information
        # -------------------------------------------------
        role = request.POST.get('role', '').strip()
        job_title = request.POST.get('job_title', '').strip()
        specialization = request.POST.get('specialization', '').strip()
        bio = request.POST.get('bio', '').strip()

        years_of_experience = request.POST.get(
            'years_of_experience',
            '0'
        ).strip()

        # -------------------------------------------------
        # Availability / Website
        # -------------------------------------------------
        is_available = request.POST.get('is_available') == 'on'
        show_on_website = request.POST.get('show_on_website') == 'on'

        # -------------------------------------------------
        # Profile Photo
        # -------------------------------------------------
        profile_photo = request.FILES.get('profile_photo')

        # -------------------------------------------------
        # Validation
        # -------------------------------------------------

        if not first_name:
            messages.error(request, 'First name is required.')
            return redirect('staff_edit', staff_id=staff.id)

        if not last_name:
            messages.error(request, 'Last name is required.')
            return redirect('staff_edit', staff_id=staff.id)

        if not email:
            messages.error(request, 'Email address is required.')
            return redirect('staff_edit', staff_id=staff.id)

        # -------------------------------------------------
        # Validate Email
        # -------------------------------------------------
        email_exists = User.objects.filter(
            email__iexact=email
        ).exclude(
            id=user.id
        ).exists()

        if email_exists:
            messages.error(
                request,
                'Another user is already using this email address.'
            )
            return redirect('staff_edit', staff_id=staff.id)

        # -------------------------------------------------
        # Validate Role
        # -------------------------------------------------
        allowed_roles = [
            User.Role.ADMIN,
            User.Role.BARBER,
            User.Role.SPA_ATTENDANT,
            User.Role.RECEPTIONIST,
            User.Role.OTHER_STAFF,
        ]

        if role not in allowed_roles:
            messages.error(
                request,
                'Please select a valid staff role.'
            )
            return redirect('staff_edit', staff_id=staff.id)

        # -------------------------------------------------
        # Prevent Owner Role
        # -------------------------------------------------
        if role == User.Role.OWNER:
            messages.error(
                request,
                'The Owner role cannot be assigned from this page.'
            )
            return redirect('staff_edit', staff_id=staff.id)

        # -------------------------------------------------
        # Validate Years of Experience
        # -------------------------------------------------
        try:
            years_of_experience = int(years_of_experience)

            if years_of_experience < 0:
                raise ValueError

        except (ValueError, TypeError):
            messages.error(
                request,
                'Years of experience must be a valid number.'
            )
            return redirect('staff_edit', staff_id=staff.id)

        # -------------------------------------------------
        # Update User
        # -------------------------------------------------
        user.first_name = first_name
        user.last_name = last_name
        user.email = email
        user.phone_number = phone_number
        user.role = role

        user.save(
            update_fields=[
                'first_name',
                'last_name',
                'email',
                'phone_number',
                'role',
                'updated_at',
            ]
        )

        # -------------------------------------------------
        # Update StaffProfile
        # -------------------------------------------------
        staff.job_title = job_title
        staff.specialization = specialization
        staff.bio = bio
        staff.years_of_experience = years_of_experience
        staff.is_available = is_available
        staff.show_on_website = show_on_website

        if profile_photo:
            staff.profile_photo = profile_photo

        staff.save()

        messages.success(
            request,
            f'{user.get_full_name()} has been updated successfully.'
        )

        return redirect(
            'staff_detail',
            staff_id=staff.id
        )

    # -------------------------------------------------
    # GET Request
    # -------------------------------------------------

    return render(
        request,
        'admin_panel/staff_edit.html',
        {
            'staff': staff,
            'user': user,
            'roles': User.Role.choices,
        }
    )


@owner_required
def staff_deactivate(request, staff_id):

    staff = get_object_or_404(
        StaffProfile.objects.select_related('user'),
        id=staff_id
    )

    user = staff.user

    # Prevent deactivating the owner account
    if user.role == User.Role.OWNER:
        messages.error(
            request,
            'The Owner account cannot be deactivated.'
        )
        return redirect('staff_detail', staff_id=staff.id)

    if request.method == 'POST':

        user.is_active = False
        user.is_active_staff = False
        user.save(
            update_fields=[
                'is_active',
                'is_active_staff',
                'updated_at',
            ]
        )

        # Also make the staff member unavailable
        staff.is_available = False
        staff.save(update_fields=['is_available'])

        messages.success(
            request,
            f'{user.get_full_name()} has been deactivated successfully.'
        )

        return redirect(
            'staff_detail',
            staff_id=staff.id
        )

    return render(
        request,
        'admin_panel/staff_deactivate.html',
        {
            'staff': staff,
        }
    )


@owner_required
def staff_reactivate(request, staff_id):

    staff = get_object_or_404(
        StaffProfile.objects.select_related('user'),
        id=staff_id
    )

    user = staff.user

    if user.role == User.Role.OWNER:
        messages.error(
            request,
            'The Owner account does not need to be reactivated.'
        )
        return redirect('staff_detail', staff_id=staff.id)

    if request.method == 'POST':

        user.is_active = True
        user.is_active_staff = True

        user.save(
            update_fields=[
                'is_active',
                'is_active_staff',
                'updated_at',
            ]
        )

        # Make them available again
        staff.is_available = True
        staff.save(update_fields=['is_available'])

        messages.success(
            request,
            f'{user.get_full_name()} has been reactivated successfully.'
        )

        return redirect(
            'staff_detail',
            staff_id=staff.id
        )

    return render(
        request,
        'admin_panel/staff_reactivate.html',
        {
            'staff': staff,
        }
    )


@owner_required
def staff_delete(request, staff_id):

    staff = get_object_or_404(
        StaffProfile.objects.select_related('user'),
        id=staff_id
    )

    user = staff.user

    # Owner cannot be deleted from the staff management section
    if user.role == User.Role.OWNER:
        messages.error(
            request,
            'The Owner account cannot be deleted.'
        )
        return redirect(
            'staff_detail',
            staff_id=staff.id
        )

    # Check appointment history
    appointment_count = staff.appointments.count()

    if request.method == 'POST':

        if appointment_count > 0:
            messages.error(
                request,
                f'{user.get_full_name()} cannot be deleted because '
                f'they have {appointment_count} appointment record(s). '
                f'Deactivate the account instead.'
            )

            return redirect(
                'staff_detail',
                staff_id=staff.id
            )

        # Store name for success message
        staff_name = user.get_full_name()

        # Delete StaffProfile first
        staff.delete()

        # Then delete User account
        user.delete()

        messages.success(
            request,
            f'{staff_name} has been permanently deleted.'
        )

        return redirect('staff_list')

    return render(
        request,
        'admin_panel/staff_delete.html',
        {
            'staff': staff,
            'appointment_count': appointment_count,
        }
    )


@owner_required
def staff_schedule(request, staff_id):

    staff = get_object_or_404(
        StaffProfile.objects.select_related('user'),
        id=staff_id
    )

    if request.method == 'POST':

        for day in range(7):

            # Get the day name for validation/error messages
            day_name = dict(
                StaffSchedule.WeekDay.choices
            )[day]

            start_time = request.POST.get(
                f'start_time_{day}'
            )

            end_time = request.POST.get(
                f'end_time_{day}'
            )

            is_day_off = request.POST.get(
                f'day_off_{day}'
            ) == 'on'

            # Validate working hours
            if not is_day_off:

                if not start_time or not end_time:
                    messages.error(
                        request,
                        f'Please provide working hours for {day_name}.'
                    )

                    return redirect(
                        'staff_schedule',
                        staff_id=staff.id
                    )

                if start_time >= end_time:
                    messages.error(
                        request,
                        f'End time must be later than start time for {day_name}.'
                    )

                    return redirect(
                        'staff_schedule',
                        staff_id=staff.id
                    )

            # Get or create the schedule for this day
            schedule, created = StaffSchedule.objects.get_or_create(
                staff=staff,
                day_of_week=day
            )

            schedule.is_day_off = is_day_off

            if is_day_off:

                schedule.start_time = '00:00'
                schedule.end_time = '00:00'

            else:

                schedule.start_time = start_time
                schedule.end_time = end_time

            schedule.save()

        messages.success(
            request,
            f'{staff.user.get_full_name()} schedule updated successfully.'
        )

        return redirect(
            'staff_schedule',
            staff_id=staff.id
        )

    # Prepare schedule rows for the template
    schedule_rows = []

    for day_value, day_name in StaffSchedule.WeekDay.choices:

        schedule = staff.schedules.filter(
            day_of_week=day_value
        ).first()

        schedule_rows.append({
            'value': day_value,
            'name': day_name,
            'schedule': schedule,
        })

    weekdays = StaffSchedule.WeekDay.choices

    return render(
        request,
        'admin_panel/staff_schedule.html',
        {
            'staff': staff,
            'weekdays': weekdays,
            'schedule_rows': schedule_rows,
        }
    )



# Service Category
@owner_required
def category_list(request):

    categories = ServiceCategory.objects.prefetch_related(
        'services'
    ).order_by('name')

    return render(
        request,
        'admin_panel/category_list.html',
        {
            'categories': categories,
        }
    )


@owner_required
def category_create(request):

    if request.method == 'POST':

        name = request.POST.get(
            'name',
            ''
        ).strip()

        description = request.POST.get(
            'description',
            ''
        ).strip()

        if not name:
            messages.error(
                request,
                'Category name is required.'
            )

            return redirect('category_create')

        if ServiceCategory.objects.filter(
            name__iexact=name
        ).exists():

            messages.error(
                request,
                'A category with this name already exists.'
            )

            return redirect('category_create')

        ServiceCategory.objects.create(
            name=name,
            description=description
        )

        messages.success(
            request,
            f'{name} category created successfully.'
        )

        return redirect('category_list')

    return render(
        request,
        'admin_panel/category_create.html'
    )


@owner_required
def category_edit(request, category_id):

    category = get_object_or_404(
        ServiceCategory,
        id=category_id
    )

    if request.method == 'POST':

        name = request.POST.get(
            'name',
            ''
        ).strip()

        description = request.POST.get(
            'description',
            ''
        ).strip()

        if not name:
            messages.error(
                request,
                'Category name is required.'
            )

            return redirect(
                'category_edit',
                category_id=category.id
            )

        duplicate = ServiceCategory.objects.filter(
            name__iexact=name
        ).exclude(
            id=category.id
        ).exists()

        if duplicate:
            messages.error(
                request,
                'Another category already uses this name.'
            )

            return redirect(
                'category_edit',
                category_id=category.id
            )

        category.name = name
        category.description = description

        category.save()

        messages.success(
            request,
            f'{category.name} updated successfully.'
        )

        return redirect(
            'category_list'
        )

    return render(
        request,
        'admin_panel/category_edit.html',
        {
            'category': category,
        }
    )


@owner_required
def category_deactivate(request, category_id):

    category = get_object_or_404(
        ServiceCategory,
        id=category_id
    )

    if request.method == 'POST':

        category.is_active = False
        category.save(update_fields=['is_active'])

        messages.success(
            request,
            f'{category.name} has been deactivated.'
        )

        return redirect('category_list')

    return render(
        request,
        'admin_panel/category_deactivate.html',
        {
            'category': category,
        }
    )


@owner_required
def category_reactivate(request, category_id):

    category = get_object_or_404(
        ServiceCategory,
        id=category_id
    )

    if request.method == 'POST':

        category.is_active = True
        category.save(update_fields=['is_active'])

        messages.success(
            request,
            f'{category.name} has been reactivated.'
        )

        return redirect('category_list')

    return render(
        request,
        'admin_panel/category_reactivate.html',
        {
            'category': category,
        }
    )


@owner_required
def category_delete(request, category_id):

    category = get_object_or_404(
        ServiceCategory,
        id=category_id
    )

    service_count = category.services.count()

    if request.method == 'POST':

        if service_count > 0:

            messages.error(
                request,
                f'{category.name} cannot be deleted because '
                f'it contains {service_count} service(s). '
                f'Deactivate the category instead.'
            )

            return redirect(
                'category_list'
            )

        category_name = category.name

        category.delete()

        messages.success(
            request,
            f'{category_name} has been permanently deleted.'
        )

        return redirect(
            'category_list'
        )

    return render(
        request,
        'admin_panel/category_delete.html',
        {
            'category': category,
            'service_count': service_count,
        }
    )



# Service Management
@owner_required
def service_list(request):

    services = Service.objects.select_related(
        'category'
    ).order_by(
        'category__name',
        'name'
    )

    return render(
        request,
        'admin_panel/service_list.html',
        {
            'services': services,
        }
    )


@owner_required
def service_create(request):

    categories = ServiceCategory.objects.filter(
        is_active=True
    ).order_by('name')

    if request.method == 'POST':

        name = request.POST.get(
            'name',
            ''
        ).strip()

        category_id = request.POST.get(
            'category'
        )

        description = request.POST.get(
            'description',
            ''
        ).strip()

        price = request.POST.get(
            'price',
            ''
        ).strip()

        duration_minutes = request.POST.get(
            'duration_minutes',
            ''
        ).strip()

        image = request.FILES.get(
            'image'
        )

        # ---------------------------------------------
        # Basic validation
        # ---------------------------------------------

        if not name:
            messages.error(
                request,
                'Service name is required.'
            )

            return redirect('service_create')

        if not category_id:
            messages.error(
                request,
                'Please select a service category.'
            )

            return redirect('service_create')

        if not price:
            messages.error(
                request,
                'Service price is required.'
            )

            return redirect('service_create')

        if not duration_minutes:
            messages.error(
                request,
                'Service duration is required.'
            )

            return redirect('service_create')

        # ---------------------------------------------
        # Category validation
        # ---------------------------------------------

        category = ServiceCategory.objects.filter(
            id=category_id,
            is_active=True
        ).first()

        if not category:
            messages.error(
                request,
                'The selected category is not available.'
            )

            return redirect('service_create')

        # ---------------------------------------------
        # Price validation
        # ---------------------------------------------

        try:
            from decimal import Decimal, InvalidOperation

            price = Decimal(price)

            if price < 0:
                raise InvalidOperation

        except (InvalidOperation, ValueError):

            messages.error(
                request,
                'Please enter a valid service price.'
            )

            return redirect('service_create')

        # ---------------------------------------------
        # Duration validation
        # ---------------------------------------------

        try:
            duration_minutes = int(duration_minutes)

            if duration_minutes <= 0:
                raise ValueError

        except (ValueError, TypeError):

            messages.error(
                request,
                'Please enter a valid service duration.'
            )

            return redirect('service_create')

        # ---------------------------------------------
        # Duplicate service check
        # ---------------------------------------------

        if Service.objects.filter(
            name__iexact=name,
            category=category
        ).exists():

            messages.error(
                request,
                'A service with this name already exists '
                'in this category.'
            )

            return redirect('service_create')

        # ---------------------------------------------
        # Create service
        # ---------------------------------------------

        Service.objects.create(
            category=category,
            name=name,
            description=description,
            price=price,
            duration_minutes=duration_minutes,
            image=image,
            is_active=True,
        )

        messages.success(
            request,
            f'{name} has been created successfully.'
        )

        return redirect('service_list')

    return render(
        request,
        'admin_panel/service_create.html',
        {
            'categories': categories,
        }
    )


@owner_required
def service_detail(request, service_id):

    service = get_object_or_404(
        Service.objects.select_related('category'),
        id=service_id
    )

    return render(
        request,
        'admin_panel/service_detail.html',
        {
            'service': service,
        }
    )


@owner_required
def service_edit(request, service_id):

    service = get_object_or_404(
        Service.objects.select_related('category'),
        id=service_id
    )

    categories = ServiceCategory.objects.filter(
        is_active=True
    ).order_by('name')

    # Include the current category if it is inactive.
    # This allows the owner to edit the service without
    # losing its current category.
    if not service.category.is_active:

        categories = ServiceCategory.objects.filter(
            id=service.category.id
        ) | categories

    if request.method == 'POST':

        name = request.POST.get(
            'name',
            ''
        ).strip()

        category_id = request.POST.get(
            'category'
        )

        description = request.POST.get(
            'description',
            ''
        ).strip()

        price = request.POST.get(
            'price',
            ''
        ).strip()

        duration_minutes = request.POST.get(
            'duration_minutes',
            ''
        ).strip()

        image = request.FILES.get(
            'image'
        )

        remove_image = request.POST.get(
            'remove_image'
        ) == 'on'

        # ---------------------------------------------
        # Basic validation
        # ---------------------------------------------

        if not name:
            messages.error(
                request,
                'Service name is required.'
            )

            return redirect(
                'service_edit',
                service_id=service.id
            )

        if not category_id:
            messages.error(
                request,
                'Please select a service category.'
            )

            return redirect(
                'service_edit',
                service_id=service.id
            )

        if not price:
            messages.error(
                request,
                'Service price is required.'
            )

            return redirect(
                'service_edit',
                service_id=service.id
            )

        if not duration_minutes:
            messages.error(
                request,
                'Service duration is required.'
            )

            return redirect(
                'service_edit',
                service_id=service.id
            )

        # ---------------------------------------------
        # Category validation
        # ---------------------------------------------

        category = ServiceCategory.objects.filter(
            id=category_id
        ).first()

        if not category:
            messages.error(
                request,
                'The selected category does not exist.'
            )

            return redirect(
                'service_edit',
                service_id=service.id
            )

        # Don't allow selecting a different inactive category
        if (
            not category.is_active
            and category.id != service.category.id
        ):
            messages.error(
                request,
                'You cannot move a service to an inactive category.'
            )

            return redirect(
                'service_edit',
                service_id=service.id
            )

        # ---------------------------------------------
        # Price validation
        # ---------------------------------------------

        try:
            from decimal import Decimal, InvalidOperation

            price = Decimal(price)

            if price < 0:
                raise InvalidOperation

        except (InvalidOperation, ValueError):

            messages.error(
                request,
                'Please enter a valid service price.'
            )

            return redirect(
                'service_edit',
                service_id=service.id
            )

        # ---------------------------------------------
        # Duration validation
        # ---------------------------------------------

        try:
            duration_minutes = int(duration_minutes)

            if duration_minutes <= 0:
                raise ValueError

        except (ValueError, TypeError):

            messages.error(
                request,
                'Please enter a valid service duration.'
            )

            return redirect(
                'service_edit',
                service_id=service.id
            )

        # ---------------------------------------------
        # Duplicate check
        # ---------------------------------------------

        duplicate = Service.objects.filter(
            name__iexact=name,
            category=category
        ).exclude(
            id=service.id
        ).exists()

        if duplicate:
            messages.error(
                request,
                'Another service with this name already exists '
                'in this category.'
            )

            return redirect(
                'service_edit',
                service_id=service.id
            )

        # ---------------------------------------------
        # Update service
        # ---------------------------------------------

        service.name = name
        service.category = category
        service.description = description
        service.price = price
        service.duration_minutes = duration_minutes

        if remove_image:
            service.image = None

        elif image:
            service.image = image

        service.save()

        messages.success(
            request,
            f'{service.name} has been updated successfully.'
        )

        return redirect(
            'service_detail',
            service_id=service.id
        )

    return render(
        request,
        'admin_panel/service_edit.html',
        {
            'service': service,
            'categories': categories,
        }
    )


@owner_required
def service_deactivate(request, service_id):

    service = get_object_or_404(
        Service,
        id=service_id
    )

    if request.method == 'POST':

        service.is_active = False

        service.save(
            update_fields=[
                'is_active',
                'updated_at',
            ]
        )

        messages.success(
            request,
            f'{service.name} has been deactivated.'
        )

        return redirect(
            'service_detail',
            service_id=service.id
        )

    return render(
        request,
        'admin_panel/service_deactivate.html',
        {
            'service': service,
        }
    )


@owner_required
def service_reactivate(request, service_id):

    service = get_object_or_404(
        Service.objects.select_related('category'),
        id=service_id
    )

    if request.method == 'POST':

        if not service.category.is_active:

            messages.error(
                request,
                f'{service.name} cannot be reactivated because '
                f'its category "{service.category.name}" is inactive. '
                f'Reactivate the category first.'
            )

            return redirect(
                'service_detail',
                service_id=service.id
            )

        service.is_active = True

        service.save(
            update_fields=[
                'is_active',
                'updated_at',
            ]
        )

        messages.success(
            request,
            f'{service.name} has been reactivated.'
        )

        return redirect(
            'service_detail',
            service_id=service.id
        )

    return render(
        request,
        'admin_panel/service_reactivate.html',
        {
            'service': service,
        }
    )


@owner_required
def service_delete(request, service_id):

    service = get_object_or_404(
        Service.objects.select_related('category'),
        id=service_id
    )

    appointment_count = service.appointments.count()

    if request.method == 'POST':

        if appointment_count > 0:

            messages.error(
                request,
                f'{service.name} cannot be deleted because '
                f'it has {appointment_count} appointment record(s). '
                f'Deactivate the service instead.'
            )

            return redirect(
                'service_detail',
                service_id=service.id
            )

        service_name = service.name

        service.delete()

        messages.success(
            request,
            f'{service_name} has been permanently deleted.'
        )

        return redirect(
            'service_list'
        )

    return render(
        request,
        'admin_panel/service_delete.html',
        {
            'service': service,
            'appointment_count': appointment_count,
        }
    )



# =========================================================
# GALLERY IMAGE MANAGEMENT
# =========================================================
@owner_required
def gallery_image_list(request):
    gallery_images = GalleryImage.objects.select_related(
        'category'
    ).order_by('-created_at')

    search_query = request.GET.get('q', '').strip()
    selected_status = request.GET.get('status', '').upper()

    if search_query:
        gallery_images = gallery_images.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )

    if selected_status == 'ACTIVE':
        gallery_images = gallery_images.filter(is_active=True)
    elif selected_status == 'INACTIVE':
        gallery_images = gallery_images.filter(is_active=False)
    elif selected_status == 'FEATURED':
        gallery_images = gallery_images.filter(is_featured=True)
    else:
        selected_status = ''

    context = {
        'gallery_images': gallery_images,
        'search_query': search_query,
        'selected_status': selected_status,
        'total_images': GalleryImage.objects.count(),
        'active_images_count': GalleryImage.objects.filter(
            is_active=True
        ).count(),
        'inactive_images_count': GalleryImage.objects.filter(
            is_active=False
        ).count(),
        'featured_images_count': GalleryImage.objects.filter(
            is_featured=True
        ).count(),
    }

    return render(
        request,
        'admin_panel/gallery_image_list.html',
        context
    )


@owner_required
def gallery_image_create(request):
    categories = ServiceCategory.objects.filter(
        is_active=True
    ).order_by('name')

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        image = request.FILES.get('image')
        category_id = request.POST.get('category', '').strip()

        is_featured = request.POST.get('is_featured') == 'on'
        is_active = request.POST.get('is_active') == 'on'

        errors = []

        if not image:
            errors.append('Please select an image to upload.')

        if image and not image.content_type.startswith('image/'):
            errors.append('Please upload a valid image file.')

        if category_id:
            try:
                category = ServiceCategory.objects.get(
                    id=category_id,
                    is_active=True
                )
            except (ServiceCategory.DoesNotExist, ValueError):
                category = None
                errors.append('Please select a valid active category.')
        else:
            category = None

        if errors:
            for error in errors:
                messages.error(request, error)

            return render(
                request,
                'admin_panel/gallery_image_form.html',
                {
                    'categories': categories,
                    'form_data': request.POST,
                    'page_title': 'Add Gallery Image',
                    'submit_label': 'Upload Image',
                }
            )

        gallery_image = GalleryImage.objects.create(
            title=title,
            description=description,
            image=image,
            category=category,
            is_featured=is_featured,
            is_active=is_active,
        )

        messages.success(
            request,
            'Gallery image uploaded successfully.'
        )

        return redirect(
            'gallery_image_detail',
            image_id=gallery_image.id
        )

    return render(
        request,
        'admin_panel/gallery_image_form.html',
        {
            'categories': categories,
            'page_title': 'Add Gallery Image',
            'submit_label': 'Upload Image',
        }
    )


@owner_required
def gallery_image_detail(request, image_id):
    gallery_image = get_object_or_404(
        GalleryImage.objects.select_related('category'),
        id=image_id
    )

    return render(
        request,
        'admin_panel/gallery_image_detail.html',
        {
            'gallery_image': gallery_image,
        }
    )


@owner_required
def gallery_image_edit(request, image_id):
    gallery_image = get_object_or_404(
        GalleryImage,
        id=image_id
    )

    # Keep the current category available even if it has since
    # been deactivated. New categories must be active.
    categories = ServiceCategory.objects.filter(
        Q(is_active=True) |
        Q(id=gallery_image.category_id)
    ).order_by('name')

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        new_image = request.FILES.get('image')
        category_id = request.POST.get('category', '').strip()

        is_featured = request.POST.get('is_featured') == 'on'
        is_active = request.POST.get('is_active') == 'on'

        errors = []

        category = None

        if category_id:
            try:
                category = categories.get(id=category_id)
            except (ServiceCategory.DoesNotExist, ValueError):
                errors.append('Please select a valid category.')

        if new_image and not new_image.content_type.startswith('image/'):
            errors.append('Please upload a valid image file.')

        if errors:
            for error in errors:
                messages.error(request, error)

            return render(
                request,
                'admin_panel/gallery_image_form.html',
                {
                    'gallery_image': gallery_image,
                    'categories': categories,
                    'form_data': request.POST,
                    'page_title': 'Edit Gallery Image',
                    'submit_label': 'Save Changes',
                }
            )

        old_image_name = gallery_image.image.name

        gallery_image.title = title
        gallery_image.description = description
        gallery_image.category = category
        gallery_image.is_featured = is_featured
        gallery_image.is_active = is_active

        if new_image:
            gallery_image.image = new_image

        gallery_image.save()

        # Remove the old image file only after the new image
        # has been saved successfully.
        if new_image and old_image_name:
            gallery_image.image.storage.delete(old_image_name)

        messages.success(
            request,
            'Gallery image updated successfully.'
        )

        return redirect(
            'gallery_image_detail',
            image_id=gallery_image.id
        )

    return render(
        request,
        'admin_panel/gallery_image_form.html',
        {
            'gallery_image': gallery_image,
            'categories': categories,
            'page_title': 'Edit Gallery Image',
            'submit_label': 'Save Changes',
        }
    )


@owner_required
@require_POST
def gallery_image_toggle_status(request, image_id):
    gallery_image = get_object_or_404(
        GalleryImage,
        id=image_id
    )

    gallery_image.is_active = not gallery_image.is_active

    gallery_image.save(update_fields=['is_active'])

    status_text = 'published' if gallery_image.is_active else 'unpublished'

    messages.success(
        request,
        f'Gallery image {status_text} successfully.'
    )

    return redirect(
        'gallery_image_detail',
        image_id=gallery_image.id
    )


@owner_required
@require_POST
def gallery_image_delete(request, image_id):
    gallery_image = get_object_or_404(
        GalleryImage,
        id=image_id
    )

    # Delete the actual uploaded file as well as the database record.
    if gallery_image.image:
        gallery_image.image.delete(save=False)

    gallery_image.delete()

    messages.success(
        request,
        'Gallery image deleted successfully.'
    )

    return redirect('gallery_image_list')




# =========================================================
# CUSTOMER REVIEW MANAGEMENT
# =========================================================

@owner_required
def review_list(request):
    """
    Display customer reviews and allow filtering and searching.
    """

    reviews = CommunityPost.objects.filter(
        post_type=CommunityPost.PostType.REVIEW
    ).select_related(
        'service'
    ).order_by('-created_at')

    search_query = request.GET.get('q', '').strip()
    selected_status = request.GET.get('status', '').upper()

    valid_statuses = [
        CommunityPost.Status.PENDING,
        CommunityPost.Status.APPROVED,
        CommunityPost.Status.REJECTED,
    ]

    if search_query:
        reviews = reviews.filter(
            Q(name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(message__icontains=search_query)
        )

    if selected_status in valid_statuses:
        reviews = reviews.filter(status=selected_status)
    elif selected_status == 'FEATURED':
        reviews = reviews.filter(
            status=CommunityPost.Status.APPROVED,
            is_featured=True
        )
    else:
        selected_status = ''

    context = {
        'reviews': reviews,
        'search_query': search_query,
        'selected_status': selected_status,

        'total_reviews': CommunityPost.objects.filter(
            post_type=CommunityPost.PostType.REVIEW
        ).count(),

        'pending_reviews_count': CommunityPost.objects.filter(
            post_type=CommunityPost.PostType.REVIEW,
            status=CommunityPost.Status.PENDING
        ).count(),

        'approved_reviews_count': CommunityPost.objects.filter(
            post_type=CommunityPost.PostType.REVIEW,
            status=CommunityPost.Status.APPROVED
        ).count(),

        'rejected_reviews_count': CommunityPost.objects.filter(
            post_type=CommunityPost.PostType.REVIEW,
            status=CommunityPost.Status.REJECTED
        ).count(),

        'featured_reviews_count': CommunityPost.objects.filter(
            post_type=CommunityPost.PostType.REVIEW,
            status=CommunityPost.Status.APPROVED,
            is_featured=True
        ).count(),
    }

    return render(
        request,
        'admin_panel/review_list.html',
        context
    )


@owner_required
def review_detail(request, review_id):
    """
    Display a review and allow the owner to manage it.
    """

    review = get_object_or_404(
        CommunityPost.objects.select_related('service'),
        id=review_id,
        post_type=CommunityPost.PostType.REVIEW
    )

    if request.method == 'POST':

        new_status = request.POST.get(
            'status',
            ''
        ).upper()

        admin_response = request.POST.get(
            'admin_response',
            ''
        ).strip()

        is_featured = request.POST.get(
            'is_featured'
        ) == 'on'

        valid_statuses = [
            CommunityPost.Status.PENDING,
            CommunityPost.Status.APPROVED,
            CommunityPost.Status.REJECTED,
        ]

        if new_status not in valid_statuses:
            messages.error(
                request,
                'Please select a valid review status.'
            )

            return redirect(
                'review_detail',
                review_id=review.id
            )

        review.status = new_status
        review.admin_response = admin_response

        # Only approved reviews can be featured.
        review.is_featured = (
            is_featured and
            new_status == CommunityPost.Status.APPROVED
        )

        review.save(
            update_fields=[
                'status',
                'admin_response',
                'is_featured',
                'updated_at',
            ]
        )

        messages.success(
            request,
            'Customer review updated successfully.'
        )

        return redirect(
            'review_detail',
            review_id=review.id
        )

    return render(
        request,
        'admin_panel/review_detail.html',
        {
            'review': review,
        }
    )


@owner_required
@require_POST
def review_delete(request, review_id):
    """
    Permanently delete a customer review.
    """

    review = get_object_or_404(
        CommunityPost,
        id=review_id,
        post_type=CommunityPost.PostType.REVIEW
    )

    customer_name = review.name

    review.delete()

    messages.success(
        request,
        f'Review from {customer_name} was deleted successfully.'
    )

    return redirect('review_list')




# =========================================================
# APPOINTMENT MANAGEMENT, REPORTS & ANALYTICS
# =========================================================
@owner_required
def appointment_list(request):

    base_appointments = Appointment.objects.select_related(
        'service',
        'staff',
        'staff__user',
    ).order_by(
        '-appointment_date',
        '-start_time',
    )

    appointments = base_appointments

    # Search
    search_query = request.GET.get('q', '').strip()

    if search_query:
        appointments = appointments.filter(
            Q(customer_name__icontains=search_query) |
            Q(customer_email__icontains=search_query) |
            Q(customer_phone__icontains=search_query) |
            Q(service__name__icontains=search_query) |
            Q(staff__user__first_name__icontains=search_query) |
            Q(staff__user__last_name__icontains=search_query) |
            Q(staff__user__username__icontains=search_query)
        )

    # Appointment status filter
    selected_status = request.GET.get('status', '').upper()

    valid_statuses = [
        value for value, label in Appointment.Status.choices
    ]

    if selected_status in valid_statuses:
        appointments = appointments.filter(status=selected_status)
    else:
        selected_status = ''

    # Payment status filter
    selected_payment_status = request.GET.get(
        'payment_status', ''
    ).upper()

    valid_payment_statuses = [
        value for value, label in Appointment.PaymentStatus.choices
    ]

    if selected_payment_status in valid_payment_statuses:
        appointments = appointments.filter(
            payment_status=selected_payment_status
        )
    else:
        selected_payment_status = ''

    # Location filter
    selected_location = request.GET.get('location', '').upper()

    valid_locations = [
        value for value, label in Appointment.Location.choices
    ]

    if selected_location in valid_locations:
        appointments = appointments.filter(
            location=selected_location
        )
    else:
        selected_location = ''

    # Date range filters
    date_from = request.GET.get('date_from', '').strip()
    date_to = request.GET.get('date_to', '').strip()

    parsed_date_from = parse_date(date_from) if date_from else None
    parsed_date_to = parse_date(date_to) if date_to else None

    if parsed_date_from:
        appointments = appointments.filter(
            appointment_date__gte=parsed_date_from
        )

    if parsed_date_to:
        appointments = appointments.filter(
            appointment_date__lte=parsed_date_to
        )

    context = {
        'appointments': appointments,

        # Overall statistics
        'total_appointments': base_appointments.count(),

        'pending_count': base_appointments.filter(
            status=Appointment.Status.PENDING
        ).count(),

        'confirmed_count': base_appointments.filter(
            status=Appointment.Status.CONFIRMED
        ).count(),

        'completed_count': base_appointments.filter(
            status=Appointment.Status.COMPLETED
        ).count(),

        'cancelled_count': base_appointments.filter(
            status=Appointment.Status.CANCELLED
        ).count(),

        # Filtered results
        'filtered_count': appointments.count(),

        # Current filter values
        'search_query': search_query,
        'selected_status': selected_status,
        'selected_payment_status': selected_payment_status,
        'selected_location': selected_location,
        'date_from': date_from,
        'date_to': date_to,

        # Dropdown choices
        'status_choices': Appointment.Status.choices,
        'payment_status_choices': Appointment.PaymentStatus.choices,
        'location_choices': Appointment.Location.choices,
    }

    return render(
        request,
        'admin_panel/appointment_list.html',
        context
    )

@owner_required
def appointment_detail(request, appointment_id):

    appointment = get_object_or_404(
        Appointment.objects.select_related(
            'service',
            'staff',
            'staff__user',
        ),
        id=appointment_id
    )

    payment = Payment.objects.filter(
        appointment=appointment
    ).first()

    status_transitions = {
        Appointment.Status.PENDING: [
            Appointment.Status.CONFIRMED,
            Appointment.Status.CANCELLED,
        ],
        Appointment.Status.CONFIRMED: [
            Appointment.Status.IN_PROGRESS,
            Appointment.Status.CANCELLED,
            Appointment.Status.NO_SHOW,
        ],
        Appointment.Status.IN_PROGRESS: [
            Appointment.Status.COMPLETED,
            Appointment.Status.CANCELLED,
        ],
    }

    available_statuses = status_transitions.get(
        appointment.status, []
    )

    available_status_choices = [
        (value, label)
        for value, label in Appointment.Status.choices
        if value in available_statuses
    ]

    staff_options = StaffProfile.objects.select_related(
        'user'
    ).filter(
        is_available=True,
        user__is_active=True,
        user__is_active_staff=True,
    ).order_by(
        'user__first_name',
        'user__last_name',
    )

    reschedule_staff_options = StaffProfile.objects.select_related(
        'user'
    ).filter(
        user__role=appointment.service.category.staff_role,
        user__is_active=True,
        user__is_active_staff=True,
        is_available=True,
    ).order_by(
        'user__first_name',
        'user__last_name'
    )

    context = {
        'appointment': appointment,
        'payment': payment,
        'available_status_choices': available_status_choices,
        'staff_options': staff_options,
        'payment_status_choices': Appointment.PaymentStatus.choices,
        'reschedule_staff_options': reschedule_staff_options,
    }

    return render(
        request,
        'admin_panel/appointment_detail.html',
        context
    )


@owner_required
@require_POST
def appointment_action(request, appointment_id):

    appointment = get_object_or_404(
        Appointment.objects.select_related(
            'service',
            'staff',
            'staff__user',
        ),
        id=appointment_id
    )

    action = request.POST.get('action', '').strip()

    # -----------------------------------------
    # UPDATE APPOINTMENT STATUS
    # -----------------------------------------

    if action == 'update_status':

        new_status = request.POST.get(
            'status', ''
        ).upper()

        allowed_transitions = {
            Appointment.Status.PENDING: [
                Appointment.Status.CONFIRMED,
                Appointment.Status.CANCELLED,
            ],

            Appointment.Status.CONFIRMED: [
                Appointment.Status.IN_PROGRESS,
                Appointment.Status.CANCELLED,
                Appointment.Status.NO_SHOW,
            ],

            Appointment.Status.IN_PROGRESS: [
                Appointment.Status.COMPLETED,
                Appointment.Status.CANCELLED,
            ],
        }

        available_transitions = allowed_transitions.get(
            appointment.status, []
        )

        if new_status not in available_transitions:
            messages.error(
                request,
                'This appointment status change is not allowed.'
            )
            return redirect(
                'appointment_detail',
                appointment_id=appointment.id
            )

        with transaction.atomic():

            appointment.status = new_status

            if new_status == Appointment.Status.COMPLETED:
                appointment.completed_at = timezone.now()
            else:
                appointment.completed_at = None

            appointment.save(
                update_fields=[
                    'status',
                    'completed_at',
                    'updated_at',
                ]
            )

            # Notify the assigned staff member.
            if appointment.staff and appointment.staff.user.is_active:

                Notification.objects.create(
                    recipient=appointment.staff.user,
                    notification_type='APPOINTMENT',
                    title='Appointment Status Updated',
                    message=(
                        f'The appointment for '
                        f'{appointment.customer_name} has been updated to '
                        f'{appointment.get_status_display()}.'
                    ),
                    appointment=appointment,
                )

        messages.success(
            request,
            'Appointment status updated successfully.'
        )

        return redirect(
            'appointment_detail',
            appointment_id=appointment.id
        )
    
    
    elif action == 'update_payment_status':
        new_payment_status = request.POST.get(
            'payment_status', ''
        ).upper()

        allowed_statuses = [
            value for value, label in Appointment.PaymentStatus.choices
        ]

        if new_payment_status not in allowed_statuses:
            messages.error(request, 'Invalid payment status selected.')
            return redirect(
                'appointment_detail',
                appointment_id=appointment.id
            )

        with transaction.atomic():
            payment = Payment.objects.select_for_update().filter(
                appointment=appointment
            ).first()

            # Create a payment record if one does not exist
            if not payment:
                payment = Payment(
                    appointment=appointment,
                    amount=appointment.price,
                    method=appointment.payment_method,
                )

            payment.status = new_payment_status

            if new_payment_status == Payment.Status.PAID:
                if not payment.paid_at:
                    payment.paid_at = timezone.now()
            else:
                payment.paid_at = None

            payment.save()

            appointment.payment_status = new_payment_status
            appointment.save(
                update_fields=['payment_status', 'updated_at']
            )

        messages.success(
            request,
            'Payment status updated successfully.'
        )

        return redirect(
            'appointment_detail',
            appointment_id=appointment.id
        )


    # -----------------------------------------
    # REASSIGN APPOINTMENT
    # -----------------------------------------

    elif action == 'reassign_staff':

        staff_id = request.POST.get('staff_id', '').strip()

        if not staff_id:
            messages.error(
                request,
                'Please select a staff member.'
            )
            return redirect(
                'appointment_detail',
                appointment_id=appointment.id
            )

        new_staff = get_object_or_404(
            StaffProfile.objects.select_related('user'),
            id=staff_id,
            is_available=True,
            user__is_active=True,
            user__is_active_staff=True,
        )

        if appointment.staff_id == new_staff.id:
            messages.info(
                request,
                'This staff member is already assigned.'
            )
            return redirect(
                'appointment_detail',
                appointment_id=appointment.id
            )

        if appointment.status in [
            Appointment.Status.COMPLETED,
            Appointment.Status.CANCELLED,
            Appointment.Status.NO_SHOW,
        ]:
            messages.error(
                request,
                'Staff cannot be reassigned to a closed appointment.'
            )
            return redirect(
                'appointment_detail',
                appointment_id=appointment.id
            )

        # A reliable overlap check needs the appointment end time.
        if not appointment.end_time:
            messages.error(
                request,
                'This appointment has no end time. Set a valid end time '
                'before reassigning staff.'
            )
            return redirect(
                'appointment_detail',
                appointment_id=appointment.id
            )

        conflicting_appointments = Appointment.objects.filter(
            staff=new_staff,
            appointment_date=appointment.appointment_date,
            start_time__lt=appointment.end_time,
        ).filter(
            Q(end_time__gt=appointment.start_time) |
            Q(end_time__isnull=True)
        ).exclude(
            id=appointment.id
        ).exclude(
            status__in=[
                Appointment.Status.COMPLETED,
                Appointment.Status.CANCELLED,
                Appointment.Status.NO_SHOW,
            ]
        )

        if conflicting_appointments.exists():
            messages.error(
                request,
                'This staff member already has an appointment during '
                'that time.'
            )
            return redirect(
                'appointment_detail',
                appointment_id=appointment.id
            )

        old_staff = appointment.staff

        with transaction.atomic():

            appointment.staff = new_staff
            appointment.save(
                update_fields=['staff', 'updated_at']
            )

            # Notify the newly assigned staff member.
            Notification.objects.create(
                recipient=new_staff.user,
                notification_type='APPOINTMENT',
                title='New Appointment Assigned',
                message=(
                    f'You have been assigned to the appointment for '
                    f'{appointment.customer_name} on '
                    f'{appointment.appointment_date:%d %b %Y} '
                    f'at {appointment.start_time:%I:%M %p}.'
                ),
                appointment=appointment,
            )

            # Notify the previous staff member if still active.
            if old_staff and old_staff.user.is_active:
                Notification.objects.create(
                    recipient=old_staff.user,
                    notification_type='APPOINTMENT',
                    title='Appointment Reassigned',
                    message=(
                        f'The appointment for {appointment.customer_name} '
                        f'has been reassigned to another staff member.'
                    ),
                    appointment=appointment,
                )

        messages.success(
            request,
            'Appointment reassigned successfully.'
        )

        return redirect(
            'appointment_detail',
            appointment_id=appointment.id
        )
    
    elif action == 'reschedule_appointment':

        if appointment.status not in [
            Appointment.Status.PENDING,
            Appointment.Status.CONFIRMED,
        ]:
            messages.error(
                request,
                'Only pending or confirmed appointments can be rescheduled.'
            )
            return redirect(
                'appointment_detail',
                appointment_id=appointment.id
            )

        new_date = request.POST.get('appointment_date', '').strip()
        new_time = request.POST.get('start_time', '').strip()
        staff_id = request.POST.get('staff_id', '').strip()

        if not new_date or not new_time or not staff_id:
            messages.error(
                request,
                'Please provide the new date, time and staff member.'
            )
            return redirect(
                'appointment_detail',
                appointment_id=appointment.id
            )

        try:
            new_date_obj = datetime.strptime(
                new_date,
                '%Y-%m-%d'
            ).date()

            new_time_obj = datetime.strptime(
                new_time,
                '%H:%M'
            ).time()

        except ValueError:
            messages.error(
                request,
                'Please provide a valid appointment date and time.'
            )
            return redirect(
                'appointment_detail',
                appointment_id=appointment.id
            )

        requested_datetime = timezone.make_aware(
            datetime.combine(
                new_date_obj,
                new_time_obj
            )
        )

        if requested_datetime <= timezone.now():
            messages.error(
                request,
                'The new appointment date and time must be in the future.'
            )
            return redirect(
                'appointment_detail',
                appointment_id=appointment.id
            )

        new_staff = get_object_or_404(
            StaffProfile.objects.select_related('user'),
            id=staff_id,
            user__role=appointment.service.category.staff_role,
            user__is_active=True,
            user__is_active_staff=True,
            is_available=True,
        )

        new_end_datetime = (
            datetime.combine(
                new_date_obj,
                new_time_obj
            )
            + timedelta(
                minutes=appointment.service.duration_minutes
            )
        )

        new_end_time = new_end_datetime.time()

        old_date = appointment.appointment_date
        old_time = appointment.start_time
        old_staff = appointment.staff

        with transaction.atomic():

            # Recheck availability immediately before saving.
            if not is_staff_available(
                new_staff,
                new_date_obj,
                new_time_obj,
                appointment.service,
                exclude_appointment_id=appointment.id
            ):
                messages.error(
                    request,
                    'The selected staff member is unavailable '
                    'for that date and time. Please choose another slot.'
                )
                return redirect(
                    'appointment_detail',
                    appointment_id=appointment.id
                )

            appointment.appointment_date = new_date_obj
            appointment.start_time = new_time_obj
            appointment.end_time = new_end_time
            appointment.staff = new_staff

            appointment.save(
                update_fields=[
                    'appointment_date',
                    'start_time',
                    'end_time',
                    'staff',
                    'updated_at',
                ]
            )

            Notification.objects.create(
                recipient=new_staff.user,
                notification_type='APPOINTMENT',
                title='Appointment Rescheduled',
                message=(
                    f'The appointment for {appointment.customer_name} '
                    f'has been scheduled for '
                    f'{new_date_obj:%d %b %Y} '
                    f'at {new_time_obj:%I:%M %p}.'
                ),
                appointment=appointment,
            )

            if old_staff and old_staff.id != new_staff.id:
                if old_staff.user.is_active:
                    Notification.objects.create(
                        recipient=old_staff.user,
                        notification_type='APPOINTMENT',
                        title='Appointment Reassigned',
                        message=(
                            f'The appointment for {appointment.customer_name} '
                            f'has been reassigned to another staff member.'
                        ),
                        appointment=appointment,
                    )

        messages.success(
            request,
            'Appointment rescheduled successfully.'
        )

        return redirect(
            'appointment_detail',
            appointment_id=appointment.id
        )

    messages.error(request, 'Invalid appointment action.')

    return redirect(
        'appointment_detail',
        appointment_id=appointment.id
    )


@owner_required
def appointment_calendar(request):

    # -----------------------------------
    # SELECT CALENDAR VIEW
    # -----------------------------------

    view_type = request.GET.get('view', 'month')

    if view_type not in ['day', 'week', 'month']:
        view_type = 'month'

    selected_date = parse_date(
        request.GET.get('date', '')
    )

    if not selected_date:
        selected_date = timezone.localdate()

    today = timezone.localdate()

    # -----------------------------------
    # CALCULATE CALENDAR DATE RANGE
    # -----------------------------------

    if view_type == 'day':

        start_date = selected_date
        end_date = selected_date

        previous_date = selected_date - timedelta(days=1)
        next_date = selected_date + timedelta(days=1)

        calendar_title = selected_date.strftime('%A, %d %B %Y')

    elif view_type == 'week':

        start_date = selected_date - timedelta(
            days=selected_date.weekday()
        )

        end_date = start_date + timedelta(days=6)

        previous_date = selected_date - timedelta(days=7)
        next_date = selected_date + timedelta(days=7)

        calendar_title = (
            f'{start_date:%d %b %Y} — {end_date:%d %b %Y}'
        )

    else:

        start_date = selected_date.replace(day=1)

        last_day = calendar.monthrange(
            selected_date.year,
            selected_date.month
        )[1]

        end_date = selected_date.replace(day=last_day)

        previous_date = (
            start_date - timedelta(days=1)
        ).replace(day=1)

        next_date = (
            end_date + timedelta(days=1)
        ).replace(day=1)

        calendar_title = selected_date.strftime('%B %Y')

    # -----------------------------------
    # MONTH / WEEK CALENDAR GRID
    # -----------------------------------

    if view_type == 'month':

        grid_start = start_date - timedelta(
            days=start_date.weekday()
        )

        grid_end = end_date + timedelta(
            days=6 - end_date.weekday()
        )

    elif view_type == 'week':

        grid_start = start_date
        grid_end = end_date

    else:

        grid_start = start_date
        grid_end = end_date

    # -----------------------------------
    # STAFF FILTER
    # -----------------------------------

    staff_options = StaffProfile.objects.select_related(
        'user'
    ).order_by(
        'user__first_name',
        'user__last_name'
    )

    selected_staff_id = request.GET.get('staff', '').strip()

    # -----------------------------------
    # FETCH APPOINTMENTS
    # -----------------------------------

    appointments = Appointment.objects.select_related(
        'service',
        'staff',
        'staff__user'
    ).filter(
        appointment_date__range=[
            grid_start,
            grid_end
        ]
    )

    if selected_staff_id.isdigit():

        appointments = appointments.filter(
            staff_id=selected_staff_id
        )

    appointments = appointments.order_by(
        'start_time'
    )

    # -----------------------------------
    # GROUP APPOINTMENTS BY DATE
    # -----------------------------------

    appointments_by_date = {}

    for appointment in appointments:

        appointment_day = appointment.appointment_date

        appointments_by_date.setdefault(
            appointment_day,
            []
        ).append(appointment)

    # -----------------------------------
    # BUILD CALENDAR DAYS
    # -----------------------------------

    calendar_days = []

    current_day = grid_start

    while current_day <= grid_end:

        calendar_days.append({
            'date': current_day,
            'appointments': appointments_by_date.get(
                current_day,
                []
            ),
            'is_today': current_day == today,
            'is_current_month': (
                current_day.month == selected_date.month
                and current_day.year == selected_date.year
            ),
        })

        current_day += timedelta(days=1)

    # -----------------------------------
    # CONTEXT
    # -----------------------------------

    context = {
        'view_type': view_type,
        'selected_date': selected_date,
        'calendar_title': calendar_title,

        'previous_date': previous_date,
        'next_date': next_date,
        'today': today,

        'calendar_days': calendar_days,

        'staff_options': staff_options,
        'selected_staff_id': selected_staff_id,

        'total_appointments': appointments.count(),

        'start_date': start_date,
        'end_date': end_date,
    }

    return render(
        request,
        'admin_panel/appointment_calendar.html',
        context
    )


@owner_required
def appointment_reports(request):

    start_date_input = request.GET.get('start_date', '')
    end_date_input = request.GET.get('end_date', '')

    start_date = parse_date(start_date_input) if start_date_input else None
    end_date = parse_date(end_date_input) if end_date_input else None

    date_filter_error = ''

    if start_date_input and not start_date:
        date_filter_error = 'Invalid start date.'

    if end_date_input and not end_date:
        date_filter_error = 'Invalid end date.'

    if start_date and end_date and start_date > end_date:
        date_filter_error = 'Start date cannot be later than end date.'
        start_date = None
        end_date = None

    # Build date filters for related appointment records.
    related_date_filter = Q()

    if start_date:
        related_date_filter &= Q(
            appointments__appointment_date__gte=start_date
        )

    if end_date:
        related_date_filter &= Q(
            appointments__appointment_date__lte=end_date
        )

    appointments = Appointment.objects.select_related(
        'service',
        'staff',
        'staff__user',
    )

    if start_date:
        appointments = appointments.filter(
            appointment_date__gte=start_date
        )

    if end_date:
        appointments = appointments.filter(
            appointment_date__lte=end_date
        )

    
    # ==========================================
    # CSV EXPORT
    # ==========================================

    if request.GET.get('export') == 'csv' and not date_filter_error:

        response = HttpResponse(
            content_type='text/csv; charset=utf-8'
        )

        response['Content-Disposition'] = (
            'attachment; filename="royal_grooming_appointment_report.csv"'
        )

        # UTF-8 BOM helps Excel recognize Nigerian and other special characters.
        response.write('\ufeff')

        writer = csv.writer(response)

        # CSV HEADERS
        writer.writerow([
            'Appointment ID',
            'Customer Name',
            'Customer Email',
            'Customer Phone',
            'Service',
            'Assigned Staff',
            'Appointment Date',
            'Start Time',
            'End Time',
            'Location',
            'Home Address',
            'Additional Directions',
            'Appointment Status',
            'Payment Method',
            'Payment Status',
            'Appointment Price (NGN)',
            'Notes',
        ])

        def safe_csv_value(value):
            value = str(value or '')

            # Protect spreadsheet users from formula injection.
            if value.lstrip().startswith(('=', '+', '-', '@')):
                value = "'" + value

            return value

        export_appointments = appointments.order_by(
            'appointment_date',
            'start_time'
        )

        for appointment in export_appointments:

            staff_name = 'Unassigned'

            if appointment.staff:
                staff_name = (
                    appointment.staff.user.get_full_name()
                    or appointment.staff.user.username
                )

            writer.writerow([
                appointment.id,
                safe_csv_value(appointment.customer_name),
                safe_csv_value(appointment.customer_email),
                safe_csv_value(appointment.customer_phone),
                safe_csv_value(appointment.service.name),
                safe_csv_value(staff_name),
                appointment.appointment_date.strftime('%Y-%m-%d'),
                appointment.start_time.strftime('%H:%M'),
                appointment.end_time.strftime('%H:%M')
                    if appointment.end_time else '',
                appointment.get_location_display(),
                safe_csv_value(appointment.home_address),
                safe_csv_value(appointment.additional_directions),
                appointment.get_status_display(),
                appointment.get_payment_method_display(),
                appointment.get_payment_status_display(),
                appointment.price,
                safe_csv_value(appointment.notes),
            ])

        return response

    # -------------------------------------------------
    # APPOINTMENT STATISTICS
    # -------------------------------------------------

    total_appointments = appointments.count()

    pending_count = appointments.filter(
        status=Appointment.Status.PENDING
    ).count()

    confirmed_count = appointments.filter(
        status=Appointment.Status.CONFIRMED
    ).count()

    in_progress_count = appointments.filter(
        status=Appointment.Status.IN_PROGRESS
    ).count()

    completed_count = appointments.filter(
        status=Appointment.Status.COMPLETED
    ).count()

    cancelled_count = appointments.filter(
        status=Appointment.Status.CANCELLED
    ).count()

    no_show_count = appointments.filter(
        status=Appointment.Status.NO_SHOW
    ).count()

    # -------------------------------------------------
    # REVENUE
    # Only completed appointments count as earned revenue.
    # Use the saved appointment price, not service.price.
    # -------------------------------------------------

    revenue_data = appointments.filter(
        status=Appointment.Status.COMPLETED
    ).aggregate(
        total=Sum('price')
    )

    total_revenue = revenue_data['total'] or 0

    # -------------------------------------------------
    # SERVICE PERFORMANCE
    # -------------------------------------------------

    service_performance = Service.objects.annotate(
        total_bookings=Count(
            'appointments',
            filter=related_date_filter
        ),

        completed_bookings=Count(
            'appointments',
            filter=(
                Q(appointments__status=Appointment.Status.COMPLETED)
                & related_date_filter
            )
        ),

        revenue=Sum(
            'appointments__price',
            filter=(
                Q(appointments__status=Appointment.Status.COMPLETED)
                & related_date_filter
            )
        ),
    ).order_by('-total_bookings')

    # -------------------------------------------------
    # STAFF PERFORMANCE
    # -------------------------------------------------

    staff_performance = StaffProfile.objects.select_related(
        'user'
    ).annotate(

        total_appointments=Count(
            'appointments',
            filter=related_date_filter
        ),

        completed_appointments=Count(
            'appointments',
            filter=(
                Q(appointments__status=Appointment.Status.COMPLETED)
                & related_date_filter
            )
        ),

        cancelled_appointments=Count(
            'appointments',
            filter=(
                Q(appointments__status=Appointment.Status.CANCELLED)
                & related_date_filter
            )
        ),

        no_show_appointments=Count(
            'appointments',
            filter=(
                Q(appointments__status=Appointment.Status.NO_SHOW)
                & related_date_filter
            )
        ),

        revenue=Sum(
            'appointments__price',
            filter=(
                Q(appointments__status=Appointment.Status.COMPLETED)
                & related_date_filter
            )
        ),

    ).order_by('-total_appointments')

    # -------------------------------------------------
    # MONTHLY APPOINTMENT TRENDS
    # -------------------------------------------------

    monthly_trends = appointments.annotate(
        month=TruncMonth('appointment_date')
    ).values(
        'month'
    ).annotate(
        total=Count('id'),
        completed=Count(
            'id',
            filter=Q(
                status=Appointment.Status.COMPLETED
            )
        ),
        cancelled=Count(
            'id',
            filter=Q(
                status=Appointment.Status.CANCELLED
            )
        ),
    ).order_by('month')


    # CHART DATA

    status_chart = {
        'labels': [
            'Pending',
            'Confirmed',
            'In Progress',
            'Completed',
            'Cancelled',
            'No Show',
        ],
        'data': [
            pending_count,
            confirmed_count,
            in_progress_count,
            completed_count,
            cancelled_count,
            no_show_count,
        ],
    }

    monthly_chart = {
        'labels': [
            trend['month'].strftime('%b %Y')
            for trend in monthly_trends
        ],
        'total': [
            trend['total']
            for trend in monthly_trends
        ],
        'completed': [
            trend['completed']
            for trend in monthly_trends
        ],
        'cancelled': [
            trend['cancelled']
            for trend in monthly_trends
        ],
    }

    service_chart = {
        'labels': [
            service.name
            for service in service_performance
        ],
        'data': [
            service.total_bookings
            for service in service_performance
        ],
    }

    staff_chart = {
        'labels': [
            staff.user.get_full_name() or staff.user.username
            for staff in staff_performance
        ],
        'data': [
            staff.total_appointments
            for staff in staff_performance
        ],
    }


    # -------------------------------------------------
    # CONTEXT
    # -------------------------------------------------

    context = {
        'total_appointments': total_appointments,

        'pending_count': pending_count,
        'confirmed_count': confirmed_count,
        'in_progress_count': in_progress_count,
        'completed_count': completed_count,
        'cancelled_count': cancelled_count,
        'no_show_count': no_show_count,

        'total_revenue': total_revenue,

        'service_performance': service_performance,
        'staff_performance': staff_performance,
        'monthly_trends': monthly_trends,
        'status_chart': status_chart,
        'monthly_chart': monthly_chart,
        'service_chart': service_chart,
        'staff_chart': staff_chart,

        'start_date_input': start_date_input,
        'end_date_input': end_date_input,
        'date_filter_error': date_filter_error,
    }

    return render(
        request,
        'admin_panel/appointment_reports.html',
        context
    )




# =========================================================
# PAYMENT MANAGEMENT
# =========================================================

@owner_required
def payment_list(request):

    payments = Payment.objects.select_related(
        'appointment',
        'appointment__service',
        'appointment__staff',
        'appointment__staff__user',
    ).order_by('-created_at')

    selected_status = request.GET.get('status', '').upper()
    search_query = request.GET.get('q', '').strip()

    valid_statuses = [
        value for value, label in Payment.Status.choices
    ]

    if selected_status in valid_statuses:
        payments = payments.filter(status=selected_status)
    else:
        selected_status = ''

    if search_query:
        payments = payments.filter(
            Q(appointment__customer_name__icontains=search_query) |
            Q(appointment__customer_email__icontains=search_query) |
            Q(appointment__customer_phone__icontains=search_query) |
            Q(transaction_reference__icontains=search_query) |
            Q(appointment__service__name__icontains=search_query)
        )

    context = {
        'payments': payments,
        'selected_status': selected_status,
        'search_query': search_query,

        'total_payments': Payment.objects.count(),

        'paid_count': Payment.objects.filter(
            status=Payment.Status.PAID
        ).count(),

        'pending_count': Payment.objects.filter(
            status=Payment.Status.PENDING
        ).count(),

        'unpaid_count': Payment.objects.filter(
            status=Payment.Status.UNPAID
        ).count(),

        'failed_count': Payment.objects.filter(
            status=Payment.Status.FAILED
        ).count(),

        'refunded_count': Payment.objects.filter(
            status=Payment.Status.REFUNDED
        ).count(),

        'paid_total': Payment.objects.filter(
            status=Payment.Status.PAID
        ).aggregate(
            total=Sum('amount')
        )['total'] or 0,

        'payment_status_choices': Payment.Status.choices,
    }

    return render(
        request,
        'admin_panel/payment_list.html',
        context
    )


@owner_required
def payment_detail(request, payment_id):

    payment = get_object_or_404(
        Payment.objects.select_related(
            'appointment',
            'appointment__service',
            'appointment__staff',
            'appointment__staff__user',
        ),
        id=payment_id
    )

    if request.method == 'POST':

        new_status = request.POST.get(
            'status',
            ''
        ).upper()

        valid_statuses = [
            value for value, label in Payment.Status.choices
        ]

        if new_status not in valid_statuses:

            messages.error(
                request,
                'Please select a valid payment status.'
            )

            return redirect(
                'payment_detail',
                payment_id=payment.id
            )

        transaction_reference = request.POST.get(
            'transaction_reference',
            ''
        ).strip()

        with transaction.atomic():

            payment.status = new_status
            payment.transaction_reference = transaction_reference

            # Record when payment is first marked as paid.
            if (
                new_status == Payment.Status.PAID
                and payment.paid_at is None
            ):
                payment.paid_at = timezone.now()

            payment.save(
                update_fields=[
                    'status',
                    'transaction_reference',
                    'paid_at',
                ]
            )

            # Keep the appointment payment status synchronized.
            appointment = payment.appointment
            appointment.payment_status = new_status

            appointment.save(
                update_fields=[
                    'payment_status',
                    'updated_at',
                ]
            )

        messages.success(
            request,
            'Payment record updated successfully.'
        )

        return redirect(
            'payment_detail',
            payment_id=payment.id
        )

    context = {
        'payment': payment,
        'appointment': payment.appointment,
        'payment_status_choices': Payment.Status.choices,
    }

    return render(
        request,
        'admin_panel/payment_detail.html',
        context
    )




# =========================================================
# CUSTOMER MANAGEMENT
# =========================================================
@owner_required
def customer_list(request):

    # -----------------------------------
    # BASE CUSTOMER QUERYSET
    # -----------------------------------

    base_customers = Customer.objects.annotate(
        total_appointments=Count(
            'appointments',
            distinct=True
        ),
        completed_appointments=Count(
            'appointments',
            filter=Q(
                appointments__status=Appointment.Status.COMPLETED
            ),
            distinct=True
        )
    ).order_by('-created_at')

    customers = base_customers

    # -----------------------------------
    # SEARCH
    # -----------------------------------

    search_query = request.GET.get('q', '').strip()

    if search_query:
        customers = customers.filter(
            Q(full_name__icontains=search_query) |
            Q(email__icontains=search_query) |
            Q(phone_number__icontains=search_query)
        )

    # -----------------------------------
    # CUSTOMER TYPE FILTER
    # -----------------------------------

    selected_type = request.GET.get('type', '').lower()

    valid_types = [
        'new',
        'returning',
        'with_appointments',
        'without_appointments',
    ]

    if selected_type == 'new':
        customers = customers.filter(
            total_appointments=1
        )

    elif selected_type == 'returning':
        customers = customers.filter(
            total_appointments__gt=1
        )

    elif selected_type == 'with_appointments':
        customers = customers.filter(
            total_appointments__gt=0
        )

    elif selected_type == 'without_appointments':
        customers = customers.filter(
            total_appointments=0
        )

    elif selected_type not in valid_types:
        selected_type = ''

    # -----------------------------------
    # PAGINATION
    # -----------------------------------

    paginator = Paginator(customers, 20)

    page_number = request.GET.get('page')

    page_obj = paginator.get_page(page_number)

    # -----------------------------------
    # CUSTOMER STATISTICS
    # -----------------------------------

    total_customers = base_customers.count()

    new_customers = base_customers.filter(
        total_appointments=1
    ).count()

    returning_customers = base_customers.filter(
        total_appointments__gt=1
    ).count()

    customers_without_appointments = base_customers.filter(
        total_appointments=0
    ).count()

    # -----------------------------------
    # CONTEXT
    # -----------------------------------

    context = {
        'customers': page_obj,
        'page_obj': page_obj,

        'total_customers': total_customers,
        'new_customers': new_customers,
        'returning_customers': returning_customers,
        'customers_without_appointments': customers_without_appointments,

        'filtered_count': customers.count(),

        'search_query': search_query,
        'selected_type': selected_type,
    }

    return render(
        request,
        'admin_panel/customer_list.html',
        context
    )



@owner_required
def customer_detail(request, customer_id):

    customer = get_object_or_404(
        Customer,
        id=customer_id
    )

    # APPOINTMENT HISTORY
    appointments = customer.appointments.select_related(
        'service',
        'staff',
        'payment'
    ).order_by(
        '-appointment_date',
        '-start_time'
    )

    total_appointments = appointments.count()

    completed_appointments = appointments.filter(
        status=Appointment.Status.COMPLETED
    ).count()

    cancelled_appointments = appointments.filter(
        status=Appointment.Status.CANCELLED
    ).count()

    upcoming_appointments = appointments.filter(
        appointment_date__gte=timezone.localdate()
    ).exclude(
        status__in=[
            Appointment.Status.COMPLETED,
            Appointment.Status.CANCELLED,
            Appointment.Status.NO_SHOW,
        ]
    ).count()

    # PAYMENT HISTORY
    payments = Payment.objects.filter(
        appointment__customer=customer
    ).select_related(
        'appointment',
        'appointment__service'
    ).order_by(
        '-created_at'
    )

    # PAYMENT STATISTICS
    payment_statistics = payments.aggregate(
        total_paid=Sum(
            'amount',
            filter=Q(status='PAID')
        ),
        outstanding_amount=Sum(
            'amount',
            filter=Q(
                status__in=[
                    'UNPAID',
                    'PENDING',
                    'FAILED',
                ]
            )
        ),
        refunded_amount=Sum(
            'amount',
            filter=Q(status='REFUNDED')
        )
    )

    total_paid = payment_statistics['total_paid'] or 0

    outstanding_amount = (
        payment_statistics['outstanding_amount'] or 0
    )

    refunded_amount = payment_statistics['refunded_amount'] or 0

    total_transactions = payments.count()

    context = {
        'customer': customer,

        # APPOINTMENTS
        'appointments': appointments,
        'total_appointments': total_appointments,
        'completed_appointments': completed_appointments,
        'cancelled_appointments': cancelled_appointments,
        'upcoming_appointments': upcoming_appointments,

        # PAYMENTS
        'payments': payments,
        'total_paid': total_paid,
        'outstanding_amount': outstanding_amount,
        'refunded_amount': refunded_amount,
        'total_transactions': total_transactions,
    }

    return render(
        request,
        'admin_panel/customer_detail.html',
        context
    )












