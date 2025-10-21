from django import forms
from django.contrib.auth.models import Group
from .models import Resource, PolicyRule, Action, Effect

class ResourceForm(forms.ModelForm):
    class Meta:
        model = Resource
        fields = ['code','name','description']

class PolicyForm(forms.ModelForm):
    class Meta:
        model = PolicyRule
        fields = ['name','resource','action','group','effect','condition_json','priority','enabled']
    action = forms.ChoiceField(choices=Action.choices)
    effect = forms.ChoiceField(choices=Effect.choices)
    group = forms.ModelChoiceField(queryset=Group.objects.all(), required=False)
