from django import forms
from django.conf import settings
from django.contrib.auth.forms import UserCreationForm
from django.core.validators import RegexValidator

SOLO_LETRAS = RegexValidator(r'^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ ]+$', 'Solo letras y espacios.')


class RegistroDoctorForm(UserCreationForm):
    nombre = forms.CharField(max_length=100, label='Nombre completo', validators=[SOLO_LETRAS])
    especialidad = forms.CharField(max_length=100, label='Especialidad', validators=[SOLO_LETRAS])
    codigo = forms.CharField(label='Código de autorización', widget=forms.PasswordInput)

    def clean_codigo(self):
        codigo = self.cleaned_data['codigo']
        if codigo != settings.CODIGO_DOCTOR:
            raise forms.ValidationError('Código incorrecto.')
        return codigo