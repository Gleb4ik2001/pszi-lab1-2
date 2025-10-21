from django.shortcuts import redirect


SENSITIVE_GROUPS = {"admin", "teacher"}

class TwoFAMiddleware:
    def __init__(self, get_response): self.get_response = get_response

    def __call__(self, request):
        path_name = getattr(request.resolver_match, 'url_name', None)
        exempt = {
            'login','logout','account_login','account_logout','account_signup',
            'twofa-select','twofa-verify-totp','twofa-send-email','twofa-verify-email',
            'totp-setup','backup-codes','choose-factor'
        }
        if request.user.is_authenticated and path_name not in exempt:
            # федеративный вход?
            via_oidc = bool(request.session.get("auth_via_oidc"))
            roles = set(request.session.get("oidc_roles", []))
            needs_stepup = via_oidc and len(roles & SENSITIVE_GROUPS) > 0

            # также требуем 2FA, если у пользователя локально включён второй фактор
            has_local_2fa = request.user.security.is_totp_enabled or \
                            request.user.security.preferred_second_factor == 'EMAIL'
            if (needs_stepup or has_local_2fa) and not request.session.get('twofa_ok'):
                return redirect('twofa-select')
        return self.get_response(request)
