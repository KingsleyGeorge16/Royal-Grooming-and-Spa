
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.shortcuts import redirect, render

from salon.models import SalonInformation
from .models import ContactMessage


def contact(request):
    salon = SalonInformation.objects.filter(is_active=True).first()

    form_data = {
        "name": "",
        "email": "",
        "phone": "",
        "subject": "",
        "message": "",
    }

    if request.method == "POST":
        form_data = {
            "name": request.POST.get("name", "").strip(),
            "email": request.POST.get("email", "").strip(),
            "phone": request.POST.get("phone", "").strip(),
            "subject": request.POST.get("subject", "").strip(),
            "message": request.POST.get("message", "").strip(),
        }

        errors = []

        if not form_data["name"]:
            errors.append("Please enter your name.")
        elif len(form_data["name"]) > 150:
            errors.append("Your name must be 150 characters or fewer.")

        if not form_data["email"]:
            errors.append("Please enter your email address.")
        else:
            try:
                validate_email(form_data["email"])
            except ValidationError:
                errors.append("Please enter a valid email address.")

        if len(form_data["phone"]) > 30:
            errors.append("Your phone number must be 30 characters or fewer.")

        if not form_data["subject"]:
            errors.append("Please enter a subject.")
        elif len(form_data["subject"]) > 200:
            errors.append("Your subject must be 200 characters or fewer.")

        if not form_data["message"]:
            errors.append("Please enter your message.")

        if errors:
            for error in errors:
                messages.error(request, error)
        else:
            ContactMessage.objects.create(
                name=form_data["name"],
                email=form_data["email"],
                phone=form_data["phone"],
                subject=form_data["subject"],
                message=form_data["message"],
            )

            messages.success(
                request,
                "Your message has been sent successfully! "
                "Thank you for contacting Royal Grooming & Spa."
            )
            return redirect("contact")

    context = {
        "salon": salon,
        "form_data": form_data,
    }

    return render(request, "contact/contact.html", context)
