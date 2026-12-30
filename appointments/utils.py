from datetime import datetime, timedelta

from django.utils import timezone

from appointments.models import Appointment
from salon.models import StaffSchedule
from accounts.models import StaffProfile


def get_staff_schedule_for_date(staff, appointment_date):
    """
    Return the staff schedule for the selected date.
    """

    weekday = appointment_date.weekday()

    return StaffSchedule.objects.filter(
        staff=staff,
        day_of_week=weekday
    ).first()


def is_staff_working_on_date(staff, appointment_date):
    """
    Check whether a staff member works on the selected date.
    """

    schedule = get_staff_schedule_for_date(
        staff,
        appointment_date
    )

    if not schedule:
        return False

    if schedule.is_day_off:
        return False

    if not schedule.start_time or not schedule.end_time:
        return False

    return True


def is_within_working_hours(
    staff,
    appointment_date,
    start_time,
    end_time
):
    """
    Check whether the complete appointment falls
    within the staff member's working hours.
    """

    schedule = get_staff_schedule_for_date(
        staff,
        appointment_date
    )

    if not schedule:
        return False

    if schedule.is_day_off:
        return False

    return (
        start_time >= schedule.start_time
        and
        end_time <= schedule.end_time
    )


def has_appointment_conflict(
    staff,
    appointment_date,
    start_time,
    end_time,
    exclude_appointment_id=None
):
    """
    Check whether the staff member has another
    appointment overlapping the requested time.
    """

    blocking_statuses = [
        Appointment.Status.PENDING,
        Appointment.Status.CONFIRMED,
        Appointment.Status.IN_PROGRESS,
    ]

    appointments = Appointment.objects.filter(
        staff=staff,
        appointment_date=appointment_date,
        status__in=blocking_statuses,
    )

    # Exclude the appointment currently being rescheduled.
    if exclude_appointment_id:
        appointments = appointments.exclude(
            id=exclude_appointment_id
        )

    for appointment in appointments:

        existing_end_time = appointment.end_time

        if not existing_end_time:
            existing_start = datetime.combine(
                appointment_date,
                appointment.start_time
            )

            existing_end = (
                existing_start
                + timedelta(
                    minutes=appointment.service.duration_minutes
                )
            )

            existing_end_time = existing_end.time()

        if (
            start_time < existing_end_time
            and end_time > appointment.start_time
        ):
            return True

    return False


def is_staff_available(
    staff,
    appointment_date,
    start_time,
    service,
    exclude_appointment_id=None
):
    """
    Determine whether a staff member is available
    for the complete duration of a service.
    """

    if not staff.user.is_active:
        return False

    if not staff.user.is_active_staff:
        return False

    if not staff.is_available:
        return False

    end_datetime = (
        datetime.combine(
            appointment_date,
            start_time
        )
        + timedelta(
            minutes=service.duration_minutes
        )
    )

    end_time = end_datetime.time()

    if not is_staff_working_on_date(
        staff,
        appointment_date
    ):
        return False

    if not is_within_working_hours(
        staff,
        appointment_date,
        start_time,
        end_time
    ):
        return False

    if has_appointment_conflict(
        staff,
        appointment_date,
        start_time,
        end_time,
        exclude_appointment_id=exclude_appointment_id
    ):
        return False

    return True



def get_available_staff(
    service,
    appointment_date,
    start_time
):
    """
    Return all staff members who can perform
    the selected service at the requested date/time.
    """

    required_role = service.category.staff_role

    staff_members = StaffProfile.objects.select_related(
        'user'
    ).filter(
        user__role=required_role,
        user__is_active=True,
        user__is_active_staff=True,
        is_available=True,
    )

    available_staff = []

    for staff in staff_members:

        if is_staff_available(
            staff,
            appointment_date,
            start_time,
            service
        ):
            available_staff.append(staff)

    return available_staff