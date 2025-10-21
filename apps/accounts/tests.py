from django.test import TestCase, Client
from django.contrib.auth.models import User
import pyotp

class AuthFlowTests(TestCase):
    def setUp(self):
        self.u = User.objects.create_user('alice', email='a@a.a', password='Passw0rd!')
        self.client = Client()

    def test_password_only_then_totp_setup(self):
        # пароль
        resp = self.client.post('/login/', {'username':'alice','password':'Passw0rd!'})
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/2fa/', resp['Location'] or '')

        # настройка TOTP
        self.client.get('/2fa/setup/totp/')
        sec = self.u.security
        secret = sec.totp_secret
        code = pyotp.TOTP(secret).now()
        resp = self.client.post('/2fa/setup/totp/', {'code': code})
        self.assertEqual(resp.status_code, 302)

    def test_login_with_totp(self):
        # включаем TOTP
        self.client.force_login(self.u)
        self.client.get('/2fa/setup/totp/')
        secret = self.u.security.totp_secret
        code = pyotp.TOTP(secret).now()
        self.client.post('/2fa/setup/totp/', {'code': code})
        self.client.logout()

        # вход: пароль -> TOTP
        self.client.post('/login/', {'username':'alice','password':'Passw0rd!'})
        code = pyotp.TOTP(secret).now()
        resp = self.client.post('/2fa/totp/', {'code': code})
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/', resp['Location'] or '')
