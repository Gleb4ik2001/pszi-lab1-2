from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import render, redirect, get_object_or_404
from .models import Resource, PolicyRule, Action, AccessLog
from .forms import ResourceForm, PolicyForm
from .decorators import policy_protect

# --- ДАШБОРД (витрина ресурсов аптеки)
@login_required
def pharmacy_dashboard(request):
    resources = Resource.objects.all()
    return render(request, 'access/dashboard.html', {'resources': resources})

# --- Демо защищённых действий ---
@policy_protect('patients', Action.VIEW)
def patients_view(request, resource):
    return render(request, 'access/patients_view.html')

@policy_protect('inventory', Action.EDIT)
def inventory_edit(request, resource):
    return render(request, 'access/inventory_edit.html')

@policy_protect('dispense', Action.DISPENSE)
def dispense_drugs(request, resource):
    return render(request, 'access/dispense.html')

# --- Управление каталогами (только для локальных админов)
staff_required = user_passes_test(lambda u: u.is_staff)

@staff_required
def resources_list(request):
    return render(request, 'access/resources_list.html', {'items': Resource.objects.all()})

@staff_required
def resource_edit(request, pk=None):
    obj = get_object_or_404(Resource, pk=pk) if pk else None
    form = ResourceForm(request.POST or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        form.save(); messages.success(request, "Сохранено"); return redirect('resources-list')
    return render(request, 'access/resource_edit.html', {'form': form})

@staff_required
def policies_list(request):
    q = PolicyRule.objects.select_related('resource','group').all()
    return render(request, 'access/policies_list.html', {'items': q})

@staff_required
def policy_edit(request, pk=None):
    obj = get_object_or_404(PolicyRule, pk=pk) if pk else None
    form = PolicyForm(request.POST or None, instance=obj)
    if request.method == 'POST' and form.is_valid():
        form.save(); messages.success(request, "Политика сохранена"); return redirect('policies-list')
    return render(request, 'access/policy_edit.html', {'form': form})

@staff_required
def audit_log(request):
    items = AccessLog.objects.select_related('user','resource')[:500]
    return render(request, 'access/audit_log.html', {'items': items})
