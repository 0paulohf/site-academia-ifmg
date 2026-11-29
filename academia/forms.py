
from decimal import Decimal

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.forms import inlineformset_factory

from .models import (
    ExercicioTreino,
    FichaTreino,
    RegistroEvolucao,
    Usuario,
)


class CadastroAlunoForm(UserCreationForm):
    idade = forms.IntegerField(min_value=1, max_value=120)
    altura = forms.DecimalField(
        max_digits=3,
        decimal_places=2,
        min_value=Decimal('0.1')
    )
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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in (
            'first_name',
            'last_name',
            'email',
            'idade',
            'sexo',
            'altura',
        ):
            self.fields[field_name].required = True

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


class FichaTreinoForm(forms.ModelForm):
    class Meta:
        model = FichaTreino
        fields = ('titulo', 'objetivo', 'divisao', 'orientacoes')
        labels = {
            'titulo': 'Nome da ficha',
            'objetivo': 'Objetivo',
            'divisao': 'Divisão do treino',
            'orientacoes': 'Orientações gerais',
        }


class ExercicioTreinoForm(forms.ModelForm):
    series = forms.IntegerField(min_value=1, required=False)

    class Meta:
        model = ExercicioTreino
        fields = (
            'nome',
            'series',
            'repeticoes',
            'carga',
            'intervalo',
            'orientacao',
        )
        labels = {
            'nome': 'Exercício',
            'series': 'Séries',
            'repeticoes': 'Repetições',
            'carga': 'Carga',
            'intervalo': 'Intervalo',
            'orientacao': 'Orientação',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['nome'].required = False
        self.fields['series'].required = False
        self.fields['repeticoes'].required = False

    def clean(self):
        cleaned_data = super().clean()
        if not any(cleaned_data.get(field) for field in ('nome', 'series', 'repeticoes')):
            return cleaned_data

        for field in ('nome', 'series', 'repeticoes'):
            if not cleaned_data.get(field):
                self.add_error(field, 'Preencha este campo para adicionar o exercício.')

        return cleaned_data


FichaTreinoExercicioFormSet = inlineformset_factory(
    FichaTreino,
    ExercicioTreino,
    form=ExercicioTreinoForm,
    extra=1,
    min_num=1,
    validate_min=True,
    max_num=20,
    validate_max=True
)
