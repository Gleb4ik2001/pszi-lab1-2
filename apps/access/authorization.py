from datetime import time, datetime
from django.utils import timezone
from .models import PolicyRule, Effect, AccessLog

def _ctx_match(user, cond: dict) -> bool:
    """Очень простой матчинг условий (демо)."""
    if not cond: return True
    for key, val in cond.items():
        # пример: {"user.is_staff": true}
        if key == "user.is_staff" and getattr(user, "is_staff", False) != bool(val):
            return False
        # пример: {"time.between": ["08:00","22:00"]}
        if key == "time.between":
            try:
                start = time.fromisoformat(val[0]); end = time.fromisoformat(val[1])
                now = timezone.localtime().time()
                if not (start <= now <= end): return False
            except Exception:
                return False
        # можно расширять под нужды
    return True

def authorize(request, user, resource, action) -> bool:
    """Возвращает True/False и пишет AccessLog. DENY имеет приоритет."""
    group_names = set(g.name for g in user.groups.all())
    decision, reason = Effect.DENY, "Default deny"

    for p in PolicyRule.objects.filter(resource=resource, action=action, enabled=True):
        group_ok = (p.group is None) or (p.group and p.group.name in group_names)
        ctx_ok = _ctx_match(user, p.condition_json or {})
        if group_ok and ctx_ok:
            if p.effect == Effect.DENY:
                decision, reason = Effect.DENY, f"Rule {p.id} DENY"
                break
            else:
                decision, reason = Effect.ALLOW, f"Rule {p.id} ALLOW"
                # продолжаем, т.к. выше может быть DENY с меньшим приоритетом —
                # но по ordering DENY с меньшим priority уже отработал бы раньше.
                break

    AccessLog.objects.create(
        user=user, resource=resource, action=action,
        decision=decision, reason=reason,
        ip=(request.META.get('REMOTE_ADDR') or None),
        user_agent=request.META.get('HTTP_USER_AGENT','')[:400]
    )
    return decision == Effect.ALLOW
