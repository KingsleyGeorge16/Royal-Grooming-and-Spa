from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render, get_object_or_404


from django.db.models import Sum
from django.utils import timezone
from appointments.models import Appointment
from salon.models import StaffSchedule
from .models import User
from django.db.models import Q
from django.core.exceptions import ValidationError
from appointments.workflow import (
    change_appointment_status,
    get_allowed_next_statuses,
)
from notifications.models import Notification
from .utils import (
    validate_profile_photo,
    delete_profile_photo,
)
from PIL import Image, UnidentifiedImageError
from django.db import transaction
from payments.models import Payment


def login_view(request):

    if request.user.is_authenticated:
        return redirect_user(request.user)

    if request.method == 'POST':

        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')

        if not username or not password:
            messages.error(
                request,
                'Please enter your username and password.'
            )
            return render(
                request,
                'accounts/login.html'
            )

        user = authenticate(
            request,
            username=username,
            password=password
        )

        if user is not None:

            if not user.is_active:
                messages.error(
                    request,
                    'Your account has been deactivated.'
                )

                return render(
                    request,
                    'accounts/login.html'
                )

            login(request, user)

            if user.must_change_password:
                return redirect('change_password')

            return redirect_user(user)

        messages.error(
            request,
            'Invalid username or password.'
        )

    return render(
        request,
        'accounts/login.html'
    )


def redirect_user(user):

    if user.role == User.Role.OWNER:
        return redirect('admin_dashboard')

    elif user.role == User.Role.ADMIN:
        return redirect('admin_dashboard')

    elif user.role == User.Role.BARBER:
        return redirect('staff_dashboard')

    elif user.role == User.Role.SPA_ATTENDANT:
        return redirect('staff_dashboard')

    elif user.role == User.Role.RECEPTIONIST:
        return redirect('staff_dashboard')

    elif user.role == User.Role.OTHER_STAFF:
        return redirect('staff_dashboard')

    return redirect('home')


def logout_view(request):

    logout(request)

    messages.success(
        request,
        'You have been logged out successfully.'
    )

    return redirect('login')


@login_required
def change_password(request):

    if request.method == 'POST':

        current_password = request.POST.get(
            'current_password',
            ''
        )

        new_password = request.POST.get(
            'new_password',
            ''
        )

        confirm_password = request.POST.get(
            'confirm_password',
            ''
        )

        if not request.user.check_password(
            current_password
        ):
            messages.error(
                request,
                'Your current password is incorrect.'
            )

            return render(
                request,
                'accounts/change_password.html'
            )

        if len(new_password) < 8:
            messages.error(
                request,
                'Your new password must contain at least 8 characters.'
            )

            return render(
                request,
                'accounts/change_password.html'
            )

        if new_password != confirm_password:
            messages.error(
                request,
                'The new passwords do not match.'
            )

            return render(
                request,
                'accounts/change_password.html'
            )

        request.user.set_password(new_password)

        request.user.must_change_password = False

        request.user.save(
            update_fields=[
                'password',
                'must_change_password'
            ]
        )

        # Keep the user logged in after changing password.
        login(
            request,
            request.user
        )

        messages.success(
            request,
            'Your password has been changed successfully.'
        )

        return redirect_user(request.user)

    return render(
        request,
        'accounts/change_password.html'
    )

  # adjust import paths


@login_required
def staff_dashboard(request):
    # ==========================================================
    # GUARDS
    # ==========================================================
    if not request.user.is_staff_member():
        return redirect('admin_dashboard')

    if request.user.must_change_password:
        return redirect('change_password')

    # ==========================================================
    # STAFF PROFILE
    # ==========================================================
    staff = request.user.staff_profile
    today = timezone.localdate()

    # ==========================================================
    # APPOINTMENTS
    # ==========================================================
    appointments = Appointment.objects.filter(
        staff=staff
    ).select_related(
        'service',
        'service__category',
    )

    today_appointments = appointments.filter(
        appointment_date=today
    ).exclude(
        status=Appointment.Status.CANCELLED
    ).order_by('start_time')

    upcoming_appointments = appointments.filter(
        Q(appointment_date__gt=today)
        | Q(
            appointment_date=today,
            start_time__gte=timezone.localtime().time(),
        )
    ).exclude(
        status__in=[
            Appointment.Status.COMPLETED,
            Appointment.Status.CANCELLED,
            Appointment.Status.NO_SHOW,
        ]
    ).order_by(
        'appointment_date',
        'start_time',
    )

    completed_appointments = appointments.filter(
        status=Appointment.Status.COMPLETED
    ).order_by(
        '-appointment_date',
        '-start_time',
    )

    # ==========================================================
    # COUNTS + EARNINGS
    # ==========================================================
    completed_count = completed_appointments.count()
    total_appointments = appointments.count()
    earnings = completed_appointments.aggregate(
        total=Sum('price')
    )['total'] or 0

    # ==========================================================
    # WEEKLY SCHEDULE
    # ==========================================================
    schedules = StaffSchedule.objects.filter(
        staff=staff
    ).order_by('day_of_week')

    # ==========================================================
    # UNREAD NOTIFICATIONS
    # ==========================================================
    unread_notifications_count = Notification.objects.filter(
        recipient=request.user,
        is_read=False,
    ).count()

    # ==========================================================
    # CONTEXT
    # ==========================================================
    context = {
        'staff': staff,
        'today': today,
        'today_appointments': today_appointments,
        'upcoming_appointments': upcoming_appointments,
        'completed_appointments': completed_appointments,
        'completed_count': completed_count,
        'total_appointments': total_appointments,
        'earnings': earnings,
        'schedules': schedules,
        'unread_notifications_count': unread_notifications_count,
    }

    return render(request, 'staff/dashboard.html', context)


@login_required
def staff_schedule_view(request):
    staff = request.user.staff_profile

    schedules = StaffSchedule.objects.filter(
        staff=staff
    ).order_by(
        'day_of_week'
    )

    return render(
        request,
        'staff/staff_schedule.html',
        {
            'staff': staff,
            'schedules': schedules,
        }
    )


@login_required
def staff_appointments(request):
    staff = request.user.staff_profile

    # Appointments assigned to this staff member
    appointments = Appointment.objects.filter(
        staff=staff
    ).select_related(
        'service',
        'service__category',
    ).order_by(
        '-appointment_date',
        'start_time',
    )

    # Optional status filter from query string
    status_filter = request.GET.get('status', '').strip()
    valid_statuses = {choice[0] for choice in Appointment.Status.choices}

    if status_filter in valid_statuses:
        appointments = appointments.filter(status=status_filter)

    context = {
        'staff': staff,
        'appointments': appointments,
        'status_filter': status_filter,
        'status_choices': Appointment.Status.choices,
    }

    return render(request, 'staff/staff_appointments.html', context)


def sync_payment_record(appointment):

    payment, created = Payment.objects.get_or_create(
        appointment=appointment,
        defaults={
            'amount': appointment.price,
            'method': appointment.payment_method,
            'status': appointment.payment_status,
            'paid_at': (
                timezone.now()
                if appointment.payment_status == Appointment.PaymentStatus.PAID
                else None
            ),
        }
    )

    # Always use the appointment's saved price
    payment.amount = appointment.price

    # Keep payment method synchronized
    payment.method = appointment.payment_method

    # Keep payment status synchronized
    payment.status = appointment.payment_status

    # Record when payment is first marked as paid
    if (
        appointment.payment_status == Appointment.PaymentStatus.PAID
        and payment.paid_at is None
    ):
        payment.paid_at = timezone.now()

    payment.save(update_fields=[
        'amount',
        'method',
        'status',
        'paid_at',
    ])
    
    
@login_required
def staff_appointment_detail(request, appointment_id):

    staff = request.user.staff_profile

    # Only fetch appointments belonging to this staff member
    appointment = get_object_or_404(
        Appointment.objects.select_related(
            'service',
            'service__category',
            'staff',
            'staff__user',
        ),
        id=appointment_id,
        staff=staff,
    )

    if request.method == 'POST':

        new_status = request.POST.get('status', '').strip()
        new_payment_status = request.POST.get(
            'payment_status', ''
        ).strip()

        valid_payment_statuses = {
            value for value, _ in Appointment.PaymentStatus.choices
        }

        if new_payment_status not in valid_payment_statuses:
            messages.error(request, 'Invalid payment status.')
            return redirect(
                'staff_appointment_detail',
                appointment_id=appointment.id
            )

        try:

            with transaction.atomic():

                # Update appointment status
                change_appointment_status(
                    appointment,
                    new_status
                )

                # Update payment status
                if appointment.payment_status != new_payment_status:

                    appointment.payment_status = new_payment_status

                    appointment.save(
                        update_fields=[
                            'payment_status',
                            'updated_at'
                        ]
                    )

                # Create or synchronize payment record
                sync_payment_record(appointment)

        except ValidationError as error:

            messages.error(request, error.message)

            return redirect(
                'staff_appointment_detail',
                appointment_id=appointment.id
            )

        messages.success(
            request,
            'Appointment and payment record updated successfully.'
        )

        return redirect(
            'staff_appointment_detail',
            appointment_id=appointment.id
        )

    allowed_status_choices = get_allowed_next_statuses(
        appointment
    )

    context = {
        'staff': staff,
        'appointment': appointment,
        'status_choices': allowed_status_choices,
        'payment_status_choices': Appointment.PaymentStatus.choices,
    }

    return render(
        request,
        'staff/staff_appointment_detail.html',
        context
    )


@login_required
def staff_profile(request):

    staff = request.user.staff_profile

    context = {
        'staff': staff,
    }

    return render(
        request,
        'staff/staff_profile.html',
        context
    )


@login_required
def staff_profile_edit(request):

    user = request.user
    staff = user.staff_profile

    if request.method == 'POST':

        first_name = request.POST.get(
            'first_name',
            ''
        ).strip()

        last_name = request.POST.get(
            'last_name',
            ''
        ).strip()

        phone_number = request.POST.get(
            'phone_number',
            ''
        ).strip()

        specialization = request.POST.get(
            'specialization',
            ''
        ).strip()

        bio = request.POST.get(
            'bio',
            ''
        ).strip()

        if not first_name:
            messages.error(
                request,
                'First name is required.'
            )

            return redirect(
                'staff_profile_edit'
            )

        if not last_name:
            messages.error(
                request,
                'Last name is required.'
            )

            return redirect(
                'staff_profile_edit'
            )

        user.first_name = first_name
        user.last_name = last_name
        user.phone_number = phone_number

        user.save(
            update_fields=[
                'first_name',
                'last_name',
                'phone_number',
                'updated_at',
            ]
        )

        staff.specialization = specialization
        staff.bio = bio

        staff.save(
            update_fields=[
                'specialization',
                'bio',
                'updated_at',
            ]
        )

        messages.success(
            request,
            'Your profile has been updated successfully.'
        )

        return redirect(
            'staff_profile'
        )

    context = {
        'staff': staff,
    }

    return render(
        request,
        'staff/staff_profile_edit.html',
        context
    )


@login_required
def staff_profile_photo(request):
    user = request.user
    staff = user.staff_profile

    if request.method != 'POST':
        return redirect('staff_profile')

    photo = request.FILES.get('profile_photo')

    is_valid, error_message = validate_profile_photo(photo)

    if not is_valid:
        messages.error(request, error_message)
        return redirect('staff_profile_edit')

    # Remember the existing file.
    old_photo_name = (
        staff.profile_photo.name
        if staff.profile_photo
        else None
    )

    try:
        # Save the new photo first.
        staff.profile_photo = photo
        staff.save(
            update_fields=[
                'profile_photo',
                'updated_at',
            ]
        )

    except Exception:
        # The old photo remains untouched because we have
        # not deleted it yet.
        messages.error(
            request,
            'The profile photo could not be uploaded. '
            'Please try again.'
        )

        return redirect('staff_profile_edit')

    # Only clean up the old photo AFTER the new photo
    # has successfully been saved.
    if old_photo_name:
        try:
            storage = staff.profile_photo.storage

            if (
                old_photo_name != staff.profile_photo.name
                and storage.exists(old_photo_name)
            ):
                storage.delete(old_photo_name)

        except Exception:
            # Do not undo a successful upload because of
            # an old-file cleanup problem.
            pass

    messages.success(
        request,
        'Your profile photo has been updated successfully.'
    )

    return redirect('staff_profile')


@login_required
def staff_profile_photo_remove(request):
    user = request.user
    staff = user.staff_profile

    if request.method != 'POST':
        return redirect('staff_profile')

    if not staff.profile_photo:
        messages.info(
            request,
            'You do not currently have a profile photo.'
        )
        return redirect('staff_profile_edit')

    old_photo = staff.profile_photo

    try:
        # Remove the database reference first.
        staff.profile_photo = None
        staff.save(
            update_fields=[
                'profile_photo',
                'updated_at',
            ]
        )

    except Exception:
        messages.error(
            request,
            'The profile photo could not be removed. '
            'Please try again.'
        )
        return redirect('staff_profile_edit')

    # Clean up the physical file after the database
    # update succeeds.
    try:
        if old_photo.storage.exists(old_photo.name):
            old_photo.storage.delete(old_photo.name)

    except Exception:
        # Database state is already correct. A cleanup
        # failure should not break the user's request.
        pass

    messages.success(
        request,
        'Your profile photo has been removed.'
    )

    return redirect('staff_profile')











