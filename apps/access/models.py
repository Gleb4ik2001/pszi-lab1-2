from django.conf import settings
from django.db import models
from django.contrib.auth.models import Group
from django.utils import timezone
from django.core.validators import RegexValidator

class Resource(models.Model):
    code = models.SlugField(unique=True, max_length=50,
                            validators=[RegexValidator(r'^[a-z0-9\-]+$')])
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)

    def __str__(self): return f"{self.name} [{self.code}]"

class Action(models.TextChoices):
    VIEW = 'VIEW', 'Просмотр'
    EDIT = 'EDIT', 'Изменение'
    DISPENSE = 'DISPENSE', 'Отпуск препаратов'
    ADMIN = 'ADMIN', 'Администрирование'

class Effect(models.TextChoices):
    ALLOW = 'ALLOW', 'Разрешить'
    DENY = 'DENY', 'Запретить'

class PolicyRule(models.Model):
    """Простая RBAC-правила + опциональный 'контекст' (атрибуты)."""
    name = models.CharField(max_length=120)
    resource = models.ForeignKey(Resource, on_delete=models.CASCADE, related_name='policies')
    action = models.CharField(max_length=20, choices=Action.choices)
    group = models.ForeignKey(Group, on_delete=models.CASCADE, null=True, blank=True,
                              help_text="Если не указана, правило применяется ко всем.")
    effect = models.CharField(max_length=10, choices=Effect.choices, default=Effect.ALLOW)
    # примитивный ABAC: JSON c требованиями к атрибутам пользователя/заявки
    condition_json = models.JSONField(blank=True, null=True,
        help_text='Напр.: {"user.is_staff": true} или {"time.between": ["08:00","22:00"]}')

    priority = models.PositiveIntegerField(default=100, help_text="Меньше — раньше.")
    enabled = models.BooleanField(default=True)

    class Meta:
        ordering = ['priority', 'id']

    def __str__(self): return f"{self.name} ({self.effect})"

class AccessLog(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    resource = models.ForeignKey(Resource, null=True, on_delete=models.SET_NULL)
    action = models.CharField(max_length=20, choices=Action.choices)
    decision = models.CharField(max_length=10, choices=Effect.choices)  # ALLOW/DENY
    reason = models.CharField(max_length=255, blank=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-created_at']
