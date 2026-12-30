from django.shortcuts import render
from .models import (
    SalonInformation,
    Service,
    GalleryImage,
    ServiceCategory,
)
from accounts.models import StaffProfile
from community.models import CommunityPost


def home(request):
    salon = SalonInformation.objects.filter(
        is_active=True
    ).first()

    featured_services = Service.objects.filter(
        is_active=True,
        category__is_active=True,
    ).select_related(
        'category'
    ).order_by(
        'category',
        'name'
    )[:6]

    featured_gallery = GalleryImage.objects.filter(
        is_active=True,
        is_featured=True,
    ).select_related(
        'category'
    ).order_by(
        '-created_at'
    )[:4]

    featured_staff = StaffProfile.objects.filter(
        user__is_active=True,
        user__is_active_staff=True,
        show_on_website=True,
    ).select_related(
        'user'
    ).order_by(
        'user__first_name',
        'user__last_name'
    )[:4]

    featured_reviews = CommunityPost.objects.filter(
        post_type=CommunityPost.PostType.REVIEW,
        status=CommunityPost.Status.APPROVED,
        is_featured=True
    ).select_related(
        'service'
    ).order_by('-created_at')[:3]

    context = {
        'salon': salon,
        'featured_services': featured_services,
        'featured_gallery': featured_gallery,
        'featured_staff': featured_staff,
        'featured_reviews': featured_reviews,
    }

    return render(
        request,
        'public/home.html',
        context
    )

def about(request):
    salon = SalonInformation.objects.filter(
        is_active=True
    ).first()

    team_members = StaffProfile.objects.filter(
        user__is_active=True,
        user__is_active_staff=True,
        show_on_website=True,
    ).select_related('user').order_by(
        'user__first_name',
        'user__last_name',
    )

    context = {
        'salon': salon,
        'team_members': team_members,
    }

    return render(request, 'public/about.html', context)


def services(request):
    salon = SalonInformation.objects.filter(
        is_active=True
    ).first()

    categories = ServiceCategory.objects.filter(
        is_active=True,
        services__is_active=True,
    ).distinct().prefetch_related(
        'services'
    ).order_by('name')

    services = Service.objects.filter(
        is_active=True,
        category__is_active=True,
    ).select_related(
        'category'
    ).order_by(
        'category__name',
        'name'
    )

    context = {
        'salon': salon,
        'categories': categories,
        'services': services,
    }

    return render(
        request,
        'public/services.html',
        context
    )

def gallery(request):
    salon = SalonInformation.objects.filter(
        is_active=True
    ).first()

    gallery_images = GalleryImage.objects.filter(
        is_active=True
    ).select_related(
        'category'
    ).order_by('-created_at')

    categories = ServiceCategory.objects.filter(
        is_active=True,
        id__in=GalleryImage.objects.filter(
            is_active=True,
            category__isnull=False,
        ).values_list('category_id', flat=True),
    ).order_by('name')

    category_id = request.GET.get('category')

    if category_id:
        if category_id.isdigit():
            gallery_images = gallery_images.filter(
                category_id=int(category_id)
            )
        else:
            gallery_images = gallery_images.none()

    context = {
        'salon': salon,
        'gallery_images': gallery_images,
        'categories': categories,
        'selected_category': category_id or '',
    }

    return render(
        request,
        'public/gallery.html',
        context,
    )