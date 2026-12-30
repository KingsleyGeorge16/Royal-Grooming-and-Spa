from django.urls import path
from . import views


urlpatterns = [
     path(
        'login/',
        views.login_view,
        name='login'
    ),

    path(
        'logout/',
        views.logout_view,
        name='logout'
    ),

    path(
        'change-password/',
        views.change_password,
        name='change_password'
    ),

    path(
        'staff/',
        views.staff_dashboard,
        name='staff_dashboard'
    ),

    path( 
        'staff/appointments/', 
        views.staff_appointments, 
        name='staff_appointments' 
    ),

    path(
        'staff/appointments/<int:appointment_id>/',
        views.staff_appointment_detail,
        name='staff_appointment_detail'
    ),

    path(
        'staff/profile/',
        views.staff_profile,
        name='staff_profile'
    ),

    path(
        'staff/profile/edit/',
        views.staff_profile_edit,
        name='staff_profile_edit'
    ),

    path(
        'staff/profile/photo/',
        views.staff_profile_photo,
        name='staff_profile_photo'
    ),

    path(
        'staff/profile/photo/remove/',
        views.staff_profile_photo_remove,
        name='staff_profile_photo_remove'
    ),
]