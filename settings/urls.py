from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from accounts import views as a
from access import views as ac


urlpatterns = [
    path('admin/', admin.site.urls),

    path('login/', a.login_view, name='login'),
    path('logout/', a.logout_view, name='logout'),
    
    path('accounts/', include('allauth.urls')),

    path('2fa/', a.twofa_select, name='twofa-select'),
    path('2fa/totp/', a.twofa_verify_totp, name='twofa-verify-totp'),
    path('2fa/email/send/', a.twofa_send_email, name='twofa-send-email'),
    path('2fa/email/verify/', a.twofa_verify_email, name='twofa-verify-email'),

    path('2fa/setup/totp/', a.totp_setup, name='totp-setup'),
    path('2fa/backup/', a.backup_codes_view, name='backup-codes'),
    path('2fa/factor/', a.choose_factor, name='choose-factor'),

    path('', a.dashboard, name='dashboard'),
]

# +access
urlpatterns += [
    path('app/', ac.pharmacy_dashboard, name='pharmacy-dashboard'),

    path('app/patients/', ac.patients_view, name='patients-view'),
    path('app/inventory/', ac.inventory_edit, name='inventory-edit'),
    path('app/dispense/', ac.dispense_drugs, name='dispense-drugs'),

    path('access/resources/', ac.resources_list, name='resources-list'),
    path('access/resources/new/', ac.resource_edit, name='resource-create'),
    path('access/resources/<int:pk>/', ac.resource_edit, name='resource-edit'),

    path('access/policies/', ac.policies_list, name='policies-list'),
    path('access/policies/new/', ac.policy_edit, name='policy-create'),
    path('access/policies/<int:pk>/', ac.policy_edit, name='policy-edit'),

    path('access/audit/', ac.audit_log, name='audit-log'),
]


if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)