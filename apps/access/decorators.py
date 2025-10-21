from functools import wraps
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404
from .models import Resource, Action
from .authorization import authorize

def policy_protect(resource_code: str, action: str):
    def decorator(view):
        @wraps(view)
        def _wrapped(request, *args, **kwargs):
            res = get_object_or_404(Resource, code=resource_code)
            if not request.user.is_authenticated:
                return HttpResponseForbidden("Требуется аутентификация")
            # наш middleware уже может потребовать step-up 2FA при необходимости
            if not authorize(request, request.user, res, action):
                return HttpResponseForbidden("Доступ запрещён политикой")
            return view(request, resource=res, *args, **kwargs)
        return _wrapped
    return decorator
