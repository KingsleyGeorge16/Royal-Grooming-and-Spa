from django.urls import path
from . import views


urlpatterns = [
    path('', views.community_home, name='community'),

    path(
        'review/submit/',
        views.submit_review,
        name='submit_review'
    ),

    path(
        'review/submitted/',
        views.review_submitted,
        name='review_submitted'
    ),
]
