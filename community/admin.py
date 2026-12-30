from django.contrib import admin
from unfold.admin import ModelAdmin
from .models import CommunityPost


@admin.register(CommunityPost)
class CommunityPost(ModelAdmin):

    list_display = (
        'name',
        'post_type',
        'rating',
        'status',
        'created_at',
    )

    list_filter = (
        'post_type',
        'status',
        'rating',
    )

    search_fields = (
        'name',
        'email',
        'message',
    )