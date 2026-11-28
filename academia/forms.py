
from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Usuario, RegistroEvolucao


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


class RegistroEvolucaoForm(forms.ModelForm):
    class Meta:
        model = RegistroEvolucao
        fields = ('peso_corporal', 'observacoes')

        labels = {
            'peso_corporal': 'Peso corporal (kg)',
            'observacoes': 'Observações',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['peso_corporal'].min_value = 0.01
