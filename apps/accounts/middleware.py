# apps/accounts/middleware.py
from django.shortcuts import redirect
from django.urls import resolve, Resolver404

EXEMPT_NAMES = {
    'login','logout','twofa-select','twofa-verify-totp','twofa-send-email',
    'twofa-verify-email','totp-setup','backup-codes','choose-factor',
    'account_login','account_logout','account_signup',
    'admin:index',
}
EXEMPT_PREFIXES = ('/2fa/','/accounts/','/admin/','/static/','/favicon.ico')

class TwoFAMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            m = resolve(request.path_info)
            path_name = f"{m.app_name}:{m.url_name}" if m.app_name else m.url_name
        except Resolver404:
            path_name = None

        def is_exempt():
            if path_name in EXEMPT_NAMES:
                return True
            return any(request.path_info.startswith(p) for p in EXEMPT_PREFIXES)

        # 🔴 критично: сразу выходим, если страница в белом списке
        if is_exempt():
            return self.get_response(request)

        if request.user.is_authenticated:
            sec = getattr(request.user, 'security', None)
            needs_2fa = bool(sec and (sec.is_totp_enabled or sec.preferred_second_factor == 'EMAIL'))

            # step-up для ролей из OIDC (если используешь)
            via_oidc = bool(request.session.get('auth_via_oidc'))
            roles = set(request.session.get('oidc_roles', []))
            if via_oidc and roles & {'admin','teacher'}:
                needs_2fa = True

            if needs_2fa and not request.session.get('twofa_ok'):
                return redirect('twofa-select')

        return self.get_response(request)
