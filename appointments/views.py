from datetime import datetime, timedelta

from django.contrib import messages
from django.core.mail import send_mail
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from accounts.models import StaffProfile
from notifications.models import Notification
from salon.models import Service, ServiceCategory

from .models import Appointment
from .utils import get_available_staff, is_staff_available
from payments.models import Payment
from customers.models import Customer


def book_appointment(request):

    categories = ServiceCategory.objects.filter(
        is_active=True
    ).order_by('name')

    # Preselect a service when the customer arrives from the Services page.
    selected_service_id = ''
    selected_category_id = ''

    requested_service_id = request.GET.get('service_id', '').strip()

    if requested_service_id.isdigit():
        preselected_service = Service.objects.filter(
            id=int(requested_service_id),
            is_active=True,
            category__is_active=True,
        ).select_related('category').first()

        if preselected_service:
            selected_service_id = str(preselected_service.id)
            selected_category_id = str(preselected_service.category_id)

    if request.method == 'POST':

        customer_name = request.POST.get('customer_name', '').strip()
        customer_email = request.POST.get('customer_email', '').strip()
        customer_phone = request.POST.get('customer_phone', '').strip()

        service_id = request.POST.get('service')
        appointment_date = request.POST.get('appointment_date')
        start_time = request.POST.get('start_time')

        location = request.POST.get('location')
        home_address = request.POST.get('home_address', '').strip()
        additional_directions = request.POST.get(
            'additional_directions',
            ''
        ).strip()

        staff_id = request.POST.get('staff')
        payment_method = request.POST.get('payment_method')

        # -----------------------------------
        # BASIC VALIDATION
        # -----------------------------------

        if not customer_name:
            messages.error(request, 'Please enter your name.')
            return redirect('book_appointment')

        if not customer_email:
            messages.error(request, 'Please enter your email address.')
            return redirect('book_appointment')

        if not customer_phone:
            messages.error(request, 'Please enter your phone number.')
            return redirect('book_appointment')

        if not service_id:
            messages.error(request, 'Please select a service.')
            return redirect('book_appointment')

        if not appointment_date:
            messages.error(request, 'Please select an appointment date.')
            return redirect('book_appointment')

        if not start_time:
            messages.error(request, 'Please select an appointment time.')
            return redirect('book_appointment')

        if not location:
            messages.error(
                request,
                'Please select where you want the service.'
            )
            return redirect('book_appointment')

        if location == Appointment.Location.HOME_SERVICE and not home_address:
            messages.error(
                request,
                'Please provide your home service address.'
            )
            return redirect('book_appointment')

        if not payment_method:
            messages.error(
                request,
                'Please select a payment method.'
            )
            return redirect('book_appointment')

        # -----------------------------------
        # SERVICE
        # -----------------------------------

        service = get_object_or_404(
            Service.objects.select_related('category'),
            id=service_id,
            is_active=True,
            category__is_active=True
        )

        # -----------------------------------
        # CALCULATE APPOINTMENT PRICE
        # -----------------------------------

        if location == Appointment.Location.HOME_SERVICE:
            appointment_price = service.price * 2
        else:
            appointment_price = service.price

        # -----------------------------------
        # DATE / TIME
        # -----------------------------------

        try:
            appointment_date_obj = datetime.strptime(
                appointment_date,
                '%Y-%m-%d'
            ).date()

            start_time_obj = datetime.strptime(
                start_time,
                '%H:%M'
            ).time()

        except ValueError:
            messages.error(
                request,
                'Please provide a valid appointment date and time.'
            )
            return redirect('book_appointment')

        requested_datetime = datetime.combine(
            appointment_date_obj,
            start_time_obj
        )

        requested_datetime = timezone.make_aware(
            requested_datetime
        )

        if requested_datetime <= timezone.now():
            messages.error(
                request,
                'Please select a future appointment time.'
            )
            return redirect('book_appointment')

        # -----------------------------------
        # FIND AVAILABLE STAFF
        # -----------------------------------

        available_staff = get_available_staff(
            service=service,
            appointment_date=appointment_date_obj,
            start_time=start_time_obj
        )

        available_staff_ids = {
            staff.id
            for staff in available_staff
        }

        selected_staff = None

        if staff_id:

            try:
                selected_staff = StaffProfile.objects.select_related(
                    'user'
                ).get(id=staff_id)

            except StaffProfile.DoesNotExist:
                messages.error(
                    request,
                    'The selected staff member could not be found.'
                )
                return redirect('book_appointment')

            if selected_staff.id not in available_staff_ids:
                messages.error(
                    request,
                    'The selected staff member is no longer available '
                    'for this time. Please choose another staff member.'
                )
                return redirect('book_appointment')

        # -----------------------------------
        # CALCULATE END TIME
        # -----------------------------------

        end_datetime = (
            datetime.combine(
                appointment_date_obj,
                start_time_obj
            )
            + timedelta(
                minutes=service.duration_minutes
            )
        )

        end_time_obj = end_datetime.time()

        # -----------------------------------
        # CREATE APPOINTMENT
        # -----------------------------------

        with transaction.atomic():

            # -----------------------------------
            # RE-CHECK STAFF AVAILABILITY
            # -----------------------------------

            if selected_staff:

                if not is_staff_available(
                    selected_staff,
                    appointment_date_obj,
                    start_time_obj,
                    service
                ):
                    messages.error(
                        request,
                        'Unfortunately, that staff member was just booked. '
                        'Please select another available time.'
                    )
                    return redirect('book_appointment')

            # -----------------------------------
            # FIND OR CREATE CUSTOMER
            # -----------------------------------

            normalized_email = customer_email.strip().lower()

            customer, created = Customer.objects.get_or_create(
                email__iexact=normalized_email,
                defaults={
                    'full_name': customer_name,
                    'email': normalized_email,
                    'phone_number': customer_phone,
                }
            )

            # Update existing customer information.
            if not created:
                customer.full_name = customer_name
                customer.email = normalized_email
                customer.phone_number = customer_phone
                customer.save()

            # -----------------------------------
            # CREATE APPOINTMENT
            # -----------------------------------

            appointment = Appointment.objects.create(
                customer=customer,
                customer_name=customer_name,
                customer_email=normalized_email,
                customer_phone=customer_phone,
                service=service,
                price=appointment_price,
                staff=selected_staff,
                appointment_date=appointment_date_obj,
                start_time=start_time_obj,
                end_time=end_time_obj,
                location=location,
                home_address=home_address
                if location == Appointment.Location.HOME_SERVICE
                else '',
                additional_directions=additional_directions
                if location == Appointment.Location.HOME_SERVICE
                else '',
                status=Appointment.Status.PENDING,
                payment_method=payment_method,
                payment_status=(
                    Appointment.PaymentStatus.PENDING
                    if payment_method == Appointment.PaymentMethod.CARD_PAYMENT
                    else Appointment.PaymentStatus.UNPAID
                ), 

            )

            
                # Automatically create payment record
            
            # Automatically create payment record
            Payment.objects.create(
                appointment=appointment,
                amount=appointment.price,
                method=appointment.payment_method,
                status=appointment.payment_status,
            )

            # -----------------------------------
            # STAFF NOTIFICATIONS
            # -----------------------------------

            notification_staff = (
                [selected_staff]
                if selected_staff
                else available_staff
            )

            for staff in notification_staff:

                Notification.objects.create(
                    recipient=staff.user,
                    notification_type=Notification.NotificationType.APPOINTMENT,
                    title='New Appointment Request',
                    message=(
                        f'{customer_name} requested '
                        f'{service.name} on '
                        f'{appointment_date_obj.strftime("%d %B %Y")} '
                        f'at {start_time_obj.strftime("%I:%M %p")}.'
                    ),
                    appointment=appointment
                )

                if staff.user.email:

                    send_mail(
                        subject='New Appointment Request',
                        message=(
                            f'Hello {staff.user.get_full_name()},\n\n'
                            f'You have a new appointment request.\n\n'
                            f'Customer: {customer_name}\n'
                            f'Phone: {customer_phone}\n'
                            f'Service: {service.name}\n'
                            f'Date: '
                            f'{appointment_date_obj.strftime("%d %B %Y")}\n'
                            f'Time: '
                            f'{start_time_obj.strftime("%I:%M %p")}\n'
                            f'Duration: '
                            f'{service.duration_minutes} minutes\n'
                            f'Location: '
                            f'{appointment.get_location_display()}\n\n'
                            f'Please log into the staff dashboard '
                            f'to manage this appointment.'
                        ),
                        from_email=None,
                        recipient_list=[staff.user.email],
                        fail_silently=True,
                    )

        messages.success(
            request,
            'Your appointment request has been submitted successfully.'
        )

        return redirect('book_appointment')

    return render(
        request,
        'public/book_appointment.html',
        {
            'categories': categories,
            'selected_category_id': selected_category_id,
            'selected_service_id': selected_service_id  
        }
    )


def services_by_category(request):

    category_id = request.GET.get('category_id')

    if not category_id:
        return JsonResponse(
            {'services': []}
        )

    services = Service.objects.filter(
        category_id=category_id,
        category__is_active=True,
        is_active=True
    ).order_by('name')

    data = []

    for service in services:

        data.append({
            'id': service.id,
            'name': service.name,
            'price': str(service.price),
            'duration': service.duration_minutes,
        })

    return JsonResponse({
        'services': data
    })


def available_staff(request):

    service_id = request.GET.get('service_id')
    appointment_date = request.GET.get('date')
    start_time = request.GET.get('time')

    if not all([
        service_id,
        appointment_date,
        start_time
    ]):
        return JsonResponse({
            'staff': []
        })

    try:
        service = Service.objects.select_related(
            'category'
        ).get(
            id=service_id,
            is_active=True,
            category__is_active=True
        )

        appointment_date_obj = datetime.strptime(
            appointment_date,
            '%Y-%m-%d'
        ).date()

        start_time_obj = datetime.strptime(
            start_time,
            '%H:%M'
        ).time()

    except (
        Service.DoesNotExist,
        ValueError
    ):
        return JsonResponse({
            'staff': []
        })

    staff_members = get_available_staff(
        service=service,
        appointment_date=appointment_date_obj,
        start_time=start_time_obj
    )

    data = []

    for staff in staff_members:

        data.append({
            'id': staff.id,
            'name': staff.user.get_full_name(),
            'role': staff.user.get_role_display(),
            'job_title': staff.job_title,
            'photo': (
                staff.profile_photo.url
                if staff.profile_photo
                else None
            ),
        })

    return JsonResponse({
        'staff': data
    })