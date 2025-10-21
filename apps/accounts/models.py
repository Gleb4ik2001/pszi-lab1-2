from django.conf import settings
from django.db import models
from django.utils import timezone
import secrets


class TwoFAType(models.TextChoices):
    TOTP = 'TOTP', 'TOTP (приложение)'
    EMAIL = 'EMAIL', 'Одноразовый код на e-mail'


class UserSecurity(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='security')
    # TOTP
    totp_secret = models.CharField(max_length=64, blank=True, default='')
    is_totp_enabled = models.BooleanField(default=False)
    # E-mail OTP (временный код + срок)
    email_otp = models.CharField(max_length=6, blank=True, default='')
    email_otp_expires_at = models.DateTimeField(null=True, blank=True)

    preferred_second_factor = models.CharField(max_length=10, choices=TwoFAType.choices, default=TwoFAType.TOTP)

    def set_email_otp(self, code: str, ttl_seconds: int = 300):
        self.email_otp = code
        self.email_otp_expires_at = timezone.now() + timezone.timedelta(seconds=ttl_seconds)

    def email_otp_valid(self, code: str) -> bool:
        if not self.email_otp or not self.email_otp_expires_at:
            return False
        if timezone.now() > self.email_otp_expires_at:
            return False
        return secrets.compare_digest(code, self.email_otp)

class BackupCode(models.Model):
    user_security = models.ForeignKey(UserSecurity, on_delete=models.CASCADE, related_name='backup_codes')
    code_hash = models.CharField(max_length=128)  # хранить в виде хеша!
    used_at = models.DateTimeField(null=True, blank=True)

    @property
    def is_used(self) -> bool:
        return self.used_at is not None
