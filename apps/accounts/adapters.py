from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.contrib.auth.models import Group
from django.utils import timezone

SENSITIVE_GROUPS = {"admin", "teacher"}  # в них требуем step-up 2FA поверх SSO

class OIDCAdapter(DefaultSocialAccountAdapter):
    def populate_user(self, request, sociallogin, data):
        # стандартное наполнение user'а
        user = super().populate_user(request, sociallogin, data)
        if not user.username:
            # гарантируем уникальный username (например, sub из OIDC)
            sub = data.get("sub") or sociallogin.account.uid
            user.username = f"oidc_{sub}"
        if not user.email:
            user.email = data.get("email", "")
        return user

    def save_user(self, request, sociallogin, form=None):
        user = super().save_user(request, sociallogin, form)
        extra = sociallogin.account.extra_data or {}
        # Keycloak кладёт роли сюда:
        roles = set(extra.get("realm_access", {}).get("roles", [])) \
                or set(extra.get("roles", []))

        # Синхронизируем группы
        for r in roles:
            g, _ = Group.objects.get_or_create(name=r)
            user.groups.add(g)

        user.last_login = timezone.now()
        user.save(update_fields=["last_login"])
        # пометим сессию как SSO
        request.session["auth_via_oidc"] = True
        request.session["oidc_roles"] = list(roles)
        return user
