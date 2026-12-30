from django.urls import path

from . import views


urlpatterns = [
    path(
        '',
        views.dashboard,
        name='admin_dashboard'
    ),

    # Customer Message Management
    path(
        'messages/',
        views.contact_message_list,
        name='contact_message_list'
    ),

    path(
        'messages/<int:message_id>/',
        views.contact_message_detail,
        name='contact_message_detail'
    ),

    path(
        'messages/<int:message_id>/update-status/',
        views.contact_message_update_status,
        name='contact_message_update_status'
    ),

    path(
        'messages/<int:message_id>/delete/',
        views.contact_message_delete,
        name='contact_message_delete'
    ),

    path(
        'messages/<int:message_id>/reply/',
        views.contact_message_reply,
        name='contact_message_reply'
    ),
    
    path(
        'staff/',
        views.staff_list,
        name='staff_list'
    ),

    path(
        'staff/create/',
        views.staff_create,
        name='staff_create'
    ),

    # Staff detail
    path(
        'staff/<int:staff_id>/',
        views.staff_detail,
        name='staff_detail'
    ),

    # Staff edit
    path(
        'staff/<int:staff_id>/edit/',
        views.staff_edit,
        name='staff_edit'
    ),

    # Staff deactivate/reactivate
    path(
        'staff/<int:staff_id>/deactivate/',
        views.staff_deactivate,
        name='staff_deactivate'
    ),

    path(
        'staff/<int:staff_id>/reactivate/',
        views.staff_reactivate,
        name='staff_reactivate'
    ),

    # Staff delete
    path(
        'staff/<int:staff_id>/delete/',
        views.staff_delete,
        name='staff_delete'
    ),

    # Staff schedule
    path(
        'staff/<int:staff_id>/schedule/',
        views.staff_schedule,
        name='staff_schedule'
    ),


    # ==========================================
    # SERVICES CATEGORY
    # ==========================================
    path(
        'categories/',
        views.category_list,
        name='category_list'
    ),

    path(
        'categories/create/',
        views.category_create,
        name='category_create'
    ),

    path(
        'categories/<int:category_id>/edit/',
        views.category_edit,
        name='category_edit'
    ),

    path(
        'categories/<int:category_id>/deactivate/',
        views.category_deactivate,
        name='category_deactivate'
    ),

    path(
        'categories/<int:category_id>/reactivate/',
        views.category_reactivate,
        name='category_reactivate'
    ),

    path(
        'categories/<int:category_id>/delete/',
        views.category_delete,
        name='category_delete'
    ),


    # ==========================================
    # SERVICES MANAGEMENT
    # ==========================================

    path(
        'services/',
        views.service_list,
        name='service_list'
    ),

    path(
        'services/create/',
        views.service_create,
        name='service_create'
    ),

    path(
        'services/<int:service_id>/',
        views.service_detail,
        name='service_detail'
    ),

    path(
        'services/<int:service_id>/edit/',
        views.service_edit,
        name='service_edit'
    ),

    path(
        'services/<int:service_id>/deactivate/',
        views.service_deactivate,
        name='service_deactivate'
    ),

    path(
        'services/<int:service_id>/reactivate/',
        views.service_reactivate,
        name='service_reactivate'
    ),

    path(
        'services/<int:service_id>/delete/',
        views.service_delete,
        name='service_delete'
    ),


    # =========================================================
    # GALLERY IMAGE MANAGEMENT
    # =========================================================

    path(
        'gallery/',
        views.gallery_image_list,
        name='gallery_image_list'
    ),

    path(
        'gallery/add/',
        views.gallery_image_create,
        name='gallery_image_create'
    ),

    path(
        'gallery/<int:image_id>/',
        views.gallery_image_detail,
        name='gallery_image_detail'
    ),

    path(
        'gallery/<int:image_id>/edit/',
        views.gallery_image_edit,
        name='gallery_image_edit'
    ),

    path(
        'gallery/<int:image_id>/toggle-status/',
        views.gallery_image_toggle_status,
        name='gallery_image_toggle_status'
    ),

    path(
        'gallery/<int:image_id>/delete/',
        views.gallery_image_delete,
        name='gallery_image_delete'
    ),


    # ==========================================
    # CUSTOMER REVIEW MANAGEMENT
    # ==========================================

    path(
        'reviews/',
        views.review_list,
        name='review_list'
    ),

    path(
        'reviews/<int:review_id>/',
        views.review_detail,
        name='review_detail'
    ),

    path(
        'reviews/<int:review_id>/delete/',
        views.review_delete,
        name='review_delete'
    ),

    # Appointment management
    path(
        'appointments/',
        views.appointment_list,
        name='appointment_list'
    ),

    path(
        'appointments/<int:appointment_id>/',
        views.appointment_detail,
        name='appointment_detail'
    ),

    path(
        'appointments/<int:appointment_id>/action/',
        views.appointment_action,
        name='appointment_action'
    ),

    path(
        'appointments/calendar/',
        views.appointment_calendar,
        name='appointment_calendar'
    ),

    # ==========================================
    # PAYMENT MANAGEMENT
    # ==========================================

    path(
        'payments/',
        views.payment_list,
        name='payment_list'
    ),

    path(
        'payments/<int:payment_id>/',
        views.payment_detail,
        name='payment_detail'
    ),

    # Appointment Reports
    path(
        'appointments/reports/',
        views.appointment_reports,
        name='appointment_reports'
    ),


    # ==========================================
    # CUSTOMER MANAGEMENT
    # ==========================================

    path(
        'customers/',
        views.customer_list,
        name='customer_list'
    ),

    path(
        'customers/<int:customer_id>/',
        views.customer_detail,
        name='customer_detail'
    ),

]