from django.shortcuts import render, redirect
from django.contrib import messages
from django.core.validators import validate_email
from django.core.exceptions import ValidationError
from django.db.models import Avg, Count

from .models import CommunityPost
from salon.models import Service
import logging

from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.urls import reverse

from notifications.models import Notification

logger = logging.getLogger(__name__)
User = get_user_model()


def community_home(request):
    """
    Public community page.
    Only approved customer reviews are displayed.
    """

    reviews = CommunityPost.objects.filter(
        post_type=CommunityPost.PostType.REVIEW,
        status=CommunityPost.Status.APPROVED
    ).select_related(
        'service'
    ).order_by(
        '-is_featured',
        '-created_at'
    )

    review_stats = reviews.aggregate(
        average_rating=Avg('rating'),
        total_reviews=Count('id')
    )

    featured_reviews = reviews.filter(
        is_featured=True
    )[:3]

    context = {
        'reviews': reviews,
        'featured_reviews': featured_reviews,
        'average_rating': review_stats['average_rating'],
        'total_reviews': review_stats['total_reviews'],
    }

    return render(request, 'community/community_home.html', context)


def submit_review(request):
    """
    Allows customers to submit reviews.
    All new reviews require owner approval.
    """

    services = Service.objects.filter(
        is_active=True
    ).order_by('name')

    if request.method == 'POST':

        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        service_id = request.POST.get('service', '').strip()
        rating = request.POST.get('rating', '').strip()
        message = request.POST.get('message', '').strip()

        errors = []

        if not name:
            errors.append('Please enter your name.')

        elif len(name) > 150:
            errors.append('Your name cannot exceed 150 characters.')

        if not email:
            errors.append('Please enter your email address.')
        else:
            try:
                validate_email(email)
            except ValidationError:
                errors.append('Please enter a valid email address.')

        if not rating:
            errors.append('Please select a star rating.')
        else:
            try:
                rating = int(rating)

                if rating < 1 or rating > 5:
                    errors.append('Your rating must be between 1 and 5.')

            except (ValueError, TypeError):
                errors.append('Please select a valid rating.')

        if not message:
            errors.append('Please write your review.')

        elif len(message) < 10:
            errors.append('Your review must contain at least 10 characters.')

        service = None

        if service_id:
            try:
                service = Service.objects.get(
                    id=service_id,
                    is_active=True
                )
            except (Service.DoesNotExist, ValueError):
                errors.append('Please select a valid service.')

        if errors:
            for error in errors:
                messages.error(request, error)

            return render(
                request,
                'community/review_form.html',
                {
                    'services': services,
                    'form_data': request.POST,
                }
            )

        
        # Save the customer's review.
        review = CommunityPost.objects.create(
            post_type=CommunityPost.PostType.REVIEW,
            name=name,
            email=email,
            service=service,
            rating=rating,
            message=message,
            status=CommunityPost.Status.PENDING,
            is_featured=False
        )

        # Find all active owner accounts.
        owners = User.objects.filter(
            role=User.Role.OWNER,
            is_active=True
        )

        # Prepare the link to the review in the admin panel.
        review_url = request.build_absolute_uri(
            reverse(
                'review_detail',
                kwargs={'review_id': review.id}
            )
        )

        # Create an in-app notification for every owner.
        notifications = []

        for owner in owners:
            notifications.append(
                Notification(
                    recipient=owner,
                    notification_type=Notification.NotificationType.COMMUNITY,
                    title='New Customer Review',
                    message=(
                        f'{name} has submitted a new {rating}-star '
                        f'customer review. It is waiting for your approval.'
                    ),
                    community_post=review
                )
            )

        if notifications:
            Notification.objects.bulk_create(notifications)

        # Send an email to every owner with a valid email address.
        for owner in owners:
            if not owner.email:
                continue

            subject = 'New Customer Review - Royal Grooming & Spa'

            email_message = f"""
        Hello {owner.get_full_name() or owner.username},

        A new customer review has been submitted on Royal Grooming & Spa.

        CUSTOMER DETAILS
        Name: {name}
        Email: {email}
        Service: {service.name if service else 'General Experience'}
        Rating: {rating}/5

        CUSTOMER REVIEW
        {message}

        REVIEW STATUS
        Pending approval

        Please visit the admin panel to review and approve or reject
        this submission.

        Manage Review:
        {review_url}

        Royal Grooming & Spa
        """

            try:
                send_mail(
                    subject=subject,
                    message=email_message,
                    from_email=None,
                    recipient_list=[owner.email],
                    fail_silently=False,
                )

            except Exception:
                # Email failure must not prevent review submission.
                logger.exception(
                    'Could not send new review notification to owner %s',
                    owner.pk
                )

        return redirect('review_submitted')


    return render(
        request,
        'community/review_form.html',
        {
            'services': services,
            'form_data': {}
        }
    )


def review_submitted(request):
    """
    Confirmation page after a customer submits a review.
    """

    return render(
        request,
        'community/review_submitted.html'
    )
