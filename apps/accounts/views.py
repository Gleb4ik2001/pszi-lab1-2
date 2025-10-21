import base64, hashlib, io, secrets
import pyotp, qrcode
from django.contrib import messages
from django.contrib.auth import authenticate, login
from django.contrib.auth import logout as django_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.mail import send_mail
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import render, redirect
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .forms import (PasswordLoginForm, TOTPVerifyForm, EmailOTPVerifyForm,
                    TOTPSetupForm, FactorChoiceForm, GenerateBackupCodesForm)
from .models import UserSecurity, BackupCode, TwoFAType


# ---------- ВХОД (фактор 1: пароль) ----------
@require_http_methods(["GET", "POST"])
def login_view(request):
    if request.method == "POST":
        form = PasswordLoginForm(request.POST)
        if form.is_valid():
            user = authenticate(
                request,
                username=form.cleaned_data['username'],
                password=form.cleaned_data['password']
            )
            if user:
                login(request, user)
                request.session['passed_password'] = True
                # Если у пользователя включен второй фактор — к верификации,
                # иначе сразу на дашборд.
                if _second_factor_required(user):
                    return redirect('twofa-select')
                return redirect('dashboard')
            messages.error(request, "Неверные учетные данные")
    else:
        form = PasswordLoginForm()
    return render(request, 'accounts/login.html', {'form': form})

def _second_factor_required(user: User) -> bool:
    sec = user.security
    return sec.is_totp_enabled or sec.preferred_second_factor == TwoFAType.EMAIL

@login_required
def twofa_select(request):
    # пропускаем проверку passed_password, если вход был через OIDC
    if not request.session.get('passed_password') and not request.session.get('auth_via_oidc'):
        return HttpResponseForbidden("Сначала пройдите вход по паролю или через SSO")

    sec = request.user.security
    if sec.is_totp_enabled:
        return redirect('twofa-verify-totp')
    else:
        return redirect('twofa-send-email')

# ---------- ВЕРИФИКАЦИЯ TOTP ----------
@login_required
@require_http_methods(["GET","POST"])
def twofa_verify_totp(request):
    if not request.session.get('passed_password'):
        return HttpResponseForbidden("Сначала пройдите вход по паролю")

    form = TOTPVerifyForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        code = form.cleaned_data['code'].strip()
        sec = request.user.security

        # 1) Попытка TOTP
        if sec.is_totp_enabled and sec.totp_secret:
            totp = pyotp.TOTP(sec.totp_secret)
            if totp.verify(code, valid_window=1):
                request.session['twofa_ok'] = True
                return redirect('dashboard')

        # 2) Попытка резервного кода
        if _try_backup_code(request.user, code):
            request.session['twofa_ok'] = True
            messages.info(request, "Использован резервный код. Сгенерируйте новый набор.")
            return redirect('dashboard')

        messages.error(request, "Неверный код")
    return render(request, 'accounts/twofa_verify_totp.html', {'form': form})

def _try_backup_code(user: User, code_input: str) -> bool:
    # сверяем SHA256(code_input) с code_hash
    digest = hashlib.sha256(code_input.encode()).hexdigest()
    bc = BackupCode.objects.filter(user_security=user.security, code_hash=digest, used_at__isnull=True).first()
    if bc:
        bc.used_at = timezone.now()
        bc.save(update_fields=['used_at'])
        return True
    return False

# ---------- ВЕРИФИКАЦИЯ E-MAIL ----------
@login_required
def twofa_send_email(request):
    if not request.session.get('passed_password'):
        return HttpResponseForbidden("Сначала пройдите вход по паролю")

    sec = request.user.security
    code = f"{secrets.randbelow(1000000):06d}"
    sec.set_email_otp(code, ttl_seconds=300)
    sec.save(update_fields=['email_otp','email_otp_expires_at'])

    send_mail(
        subject="Ваш одноразовый код",
        message=f"Ваш код: {code} (действителен 5 минут)",
        from_email=None,
        recipient_list=[request.user.email],
        fail_silently=True
    )
    messages.info(request, "Код отправлен на e-mail")
    return redirect('twofa-verify-email')

@login_required
@require_http_methods(["GET","POST"])
def twofa_verify_email(request):
    if not request.session.get('passed_password'):
        return HttpResponseForbidden("Сначала пройдите вход по паролю")

    form = EmailOTPVerifyForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        code = form.cleaned_data['code'].strip()
        sec = request.user.security
        if sec.email_otp_valid(code) or _try_backup_code(request.user, code):
            request.session['twofa_ok'] = True
            return redirect('dashboard')
        messages.error(request, "Неверный или просроченный код")
    return render(request, 'accounts/twofa_verify_email.html', {'form': form})

# ---------- НАСТРОЙКА TOTP (пользователем) ----------
@login_required
def totp_setup(request):
    sec = request.user.security
    if not sec.totp_secret:
        # создаём секрет
        sec.totp_secret = pyotp.random_base32()  # длина 32, подходит для GA
        sec.save(update_fields=['totp_secret'])

    issuer = "SecLab-Django"
    account = request.user.username
    uri = pyotp.totp.TOTP(sec.totp_secret).provisioning_uri(name=account, issuer_name=issuer)

    # генерируем QR в памяти
    img = qrcode.make(uri)
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    qr_b64 = base64.b64encode(buf.getvalue()).decode()

    form = TOTPSetupForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        code = form.cleaned_data['code'].strip()
        if pyotp.TOTP(sec.totp_secret).verify(code, valid_window=1):
            sec.is_totp_enabled = True
            sec.preferred_second_factor = TwoFAType.TOTP
            # чистим e-mail OTP (необязательно)
            sec.email_otp = ''
            sec.email_otp_expires_at = None
            sec.save()
            messages.success(request, "TOTP включён.")
            return redirect('backup-codes')
        else:
            messages.error(request, "Код не подошёл. Проверьте время на устройстве.")
    return render(request, 'accounts/totp_setup.html', {'qr_b64': qr_b64, 'secret': sec.totp_secret, 'form': form})

# ---------- Резервные коды ----------
@login_required
@require_http_methods(["GET","POST"])
def backup_codes_view(request):
    form = GenerateBackupCodesForm(request.POST or None)
    codes = []
    if request.method == 'POST' and form.is_valid():
        BackupCode.objects.filter(user_security=request.user.security).delete()
        for _ in range(form.cleaned_data['count']):
            plain = secrets.token_urlsafe(8)[:10]  # удобно переписывать
            digest = hashlib.sha256(plain.encode()).hexdigest()
            BackupCode.objects.create(user_security=request.user.security, code_hash=digest)
            codes.append(plain)
        # ВАЖНО: показать пользователю только один раз
        return render(request, 'accounts/backup_codes_once.html', {'codes': codes})
    # список использованных/активных (без раскрытия значений)
    existing = request.user.security.backup_codes.all().order_by('id')
    return render(request, 'accounts/backup_codes.html', {'form': form, 'existing': existing})

# ---------- Переключение предпочитаемого фактора ----------
@login_required
@require_http_methods(["GET","POST"])
def choose_factor(request):
    sec = request.user.security
    form = FactorChoiceForm(request.POST or None, initial={'factor': sec.preferred_second_factor})
    if request.method == 'POST' and form.is_valid():
        sec.preferred_second_factor = form.cleaned_data['factor']
        sec.save(update_fields=['preferred_second_factor'])
        messages.success(request, "Предпочтительный второй фактор обновлён.")
        return redirect('dashboard')
    return render(request, 'accounts/choose_factor.html', {'form': form})

# ---------- Демонстрационная защищённая страница ----------
@login_required
def dashboard(request):
    # мидлвар уже потребует twofa_ok
    return render(request, 'accounts/dashboard.html')

def logout_view(request):
    django_logout(request)
    return redirect('login')


def oidc_logout(request):
    django_logout(request)
    # для Keycloak:
    end_session = "http://localhost:8080/realms/seclab/protocol/openid-connect/logout"
    post_logout_redirect = "http://localhost:8000/accounts/login/"
    return redirect(f"{end_session}?post_logout_redirect_uri={post_logout_redirect}")