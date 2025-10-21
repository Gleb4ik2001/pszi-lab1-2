from django import forms


class PasswordLoginForm(forms.Form):
    username = forms.CharField()
    password = forms.CharField(widget=forms.PasswordInput)

class TOTPVerifyForm(forms.Form):
    code = forms.CharField(label='Код из приложения', max_length=6)

class EmailOTPVerifyForm(forms.Form):
    code = forms.CharField(label='Код из e-mail', max_length=6)

class TOTPSetupForm(forms.Form):
    code = forms.CharField(label='Код подтверждения (из приложения)', max_length=6)

class FactorChoiceForm(forms.Form):
    factor = forms.ChoiceField(choices=[('TOTP','TOTP'), ('EMAIL','EMAIL')])

class GenerateBackupCodesForm(forms.Form):
    count = forms.IntegerField(min_value=5, max_value=20, initial=10)
