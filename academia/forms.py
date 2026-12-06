
from decimal import Decimal

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.forms import inlineformset_factory

from .models import (
    Exercicio,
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
    # Limites usados na tela de criação da ficha.
    series = forms.IntegerField(label='Séries', min_value=1, max_value=30)
    intervalo = forms.IntegerField(
        label='Intervalo (segundos)',
        min_value=0,
        max_value=3600
    )

    class Meta:
        model = ExercicioTreino
        fields = ('nome', 'series', 'repeticoes', 'carga', 'intervalo', 'orientacao')
        labels = {
            'nome': 'Nome do exercício',
            'repeticoes': 'Repetições',
            'carga': 'Carga prevista',
            'orientacao': 'Orientação de execução',
        }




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


class CadastroInstrutorForm(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Usuario
        fields = ('identificador', 'first_name', 'last_name', 'email')
        labels = {
            'identificador': 'Identificador de login',
            'first_name': 'Nome',
            'last_name': 'Sobrenome',
            'email': 'E-mail',
        }

class CadastroExercicioForm(forms.ModelForm):
    class Meta:
        model = Exercicio
        fields = (
            'nome',
            'grupo_muscular_principal',
            'descricao',
            'video_caminho',
        )
        labels = {
            'nome': 'Nome do exercício',
            'grupo_muscular_principal': 'Grupo muscular principal',
            'descricao': 'Descrição',
            'video_caminho': 'Caminho do vídeo',
        }
        widgets = {
            'nome': forms.TextInput(attrs={
                'placeholder': 'Ex.: Supino reto',
            }),
            'grupo_muscular_principal': forms.TextInput(attrs={
                'placeholder': 'Ex.: Peitoral',
            }),
            'descricao': forms.Textarea(attrs={
                'rows': 3,
                'placeholder': 'Descreva como o exercício é realizado.',
            }),
            'video_caminho': forms.TextInput(attrs={
                'placeholder': 'Ex.: exercicios/Supino reto.mp4',
            }),
        }