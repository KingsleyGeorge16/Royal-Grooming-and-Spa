from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from django.shortcuts import redirect


def password_change_required(view_func):

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if (
            request.user.is_authenticated
            and request.user.must_change_password
        ):
            return redirect('change_password')

        return view_func(
            request,
            *args,
            **kwargs
        )

    return wrapper


def owner_required(view_func):

    @wraps(view_func)
    def wrapper(request, *args, **kwargs):

        if not request.user.is_authenticated:
            return redirect('login')

        if request.user.role != 'OWNER':
            messages.error(
                request,
                'You do not have permission to access this page.'
            )

            return redirect('home')

        if request.user.must_change_password:
            return redirect('change_password')

        return view_func(
            request,
            *args,
            **kwargs
        )

    return wrapper