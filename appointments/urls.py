from django.urls import path
from . import views

urlpatterns = [
    path('book/', views.book_appointment, name='book_appointment'),

    path(
        'services-by-category/',
        views.services_by_category,
        name='services_by_category'
    ),

    path(
        'available-staff/',
        views.available_staff,
        name='available_staff'
    ),
]