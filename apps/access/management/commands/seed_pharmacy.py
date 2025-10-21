from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from access.models import Resource, PolicyRule, Action, Effect

class Command(BaseCommand):
    help = "Создаёт демо-ресурсы/политики для аптеки"

    def handle(self, *args, **opts):
        # Группы
        g_pharmacist, _ = Group.objects.get_or_create(name='pharmacist')
        g_manager, _ = Group.objects.get_or_create(name='manager')
        g_doctor, _ = Group.objects.get_or_create(name='doctor')

        # Ресурсы
        r_pat = Resource.objects.get_or_create(code='patients', defaults={"name":"Пациентские данные"})[0]
        r_inv = Resource.objects.get_or_create(code='inventory', defaults={"name":"Склад лекарств"})[0]
        r_dsp = Resource.objects.get_or_create(code='dispense',  defaults={"name":"Отпуск препаратов"})[0]

        # Политики (приоритет: ниже число — раньше)
        PolicyRule.objects.get_or_create(
            name="Пациенты: просмотр докторам",
            resource=r_pat, action=Action.VIEW, group=g_doctor,
            effect=Effect.ALLOW, priority=10, enabled=True)

        PolicyRule.objects.get_or_create(
            name="Склад: редактирование менеджерам",
            resource=r_inv, action=Action.EDIT, group=g_manager,
            effect=Effect.ALLOW, priority=10, enabled=True)

        PolicyRule.objects.get_or_create(
            name="Отпуск: только фармацевтам, с 08:00 до 22:00",
            resource=r_dsp, action=Action.DISPENSE, group=g_pharmacist,
            effect=Effect.ALLOW, priority=10, enabled=True,
            condition_json={"time.between": ["08:00","22:00"]})

        # Глобальный дефолт-денай (не обязателен — у нас и так default deny)
        self.stdout.write(self.style.SUCCESS("Демо политики и ресурсы готовы"))
