from django.http import HttpResponseForbidden

def roles_required(*roles):
    roles = set(roles)
    def wrapper(view):
        def inner(request, *a, **kw):
            if not request.user.is_authenticated:
                return HttpResponseForbidden("Auth required")
            user_roles = set(g.name for g in request.user.groups.all())
            if not (user_roles & set(roles)):
                return HttpResponseForbidden("Insufficient role")
            return view(request, *a, **kw)
        return inner
    return wrapper
