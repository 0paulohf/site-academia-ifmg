
from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import Usuario


class CadastroAlunoForm(UserCreationForm):
    peso_corporal = forms.DecimalField(
    max_digits=5,
    decimal_places=2,
    min_value=0.01,
    label='Peso (kg)'
    )
    
    class Meta:
        model = Usuario
        fields = (
            'identificador',
            'first_name',
            'last_name',
            'email',
            'idade',
            'sexo',
            'altura',
            'peso_corporal',
        )

    def save(self, commit=True):
        usuario = super().save(commit=False)
        usuario.perfil = 'aluno'

        if commit:
            usuario.save()

        return usuario
