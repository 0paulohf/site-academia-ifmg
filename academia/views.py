
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse

from .forms import (
    CadastroAlunoForm,
    RegistroEvolucaoForm,
)
from .models import Usuario, RegistroEvolucao


class LoginPorPerfilView(LoginView):
    template_name = 'academia/login.html'

    def get_success_url(self):
        destinos = {
            'aluno': 'painel_aluno',
            'instrutor': 'painel_instrutor',
            'administrador': 'painel_administrador',
        }

        destino = destinos.get(self.request.user.perfil)

        if destino is None:
            raise PermissionDenied

        return reverse(destino)


@login_required
def painel_aluno(request):
    if request.user.perfil != 'aluno':
        raise PermissionDenied

    return render(request, 'academia/dashboard_aluno.html')


@login_required
def listar_treinos(request):
    if request.user.perfil != 'aluno':
        raise PermissionDenied

    return render(request, 'academia/treinos.html', {
        'workouts': []
    })


@login_required
def meu_progresso(request):
    if request.user.perfil != 'aluno':
        raise PermissionDenied

    return render(request, 'academia/meuProgresso.html')


@login_required
def painel_instrutor(request):
    if request.user.perfil != 'instrutor':
        raise PermissionDenied

    return render(request, 'academia/dashboard_instrutor.html')


@login_required
def painel_administrador(request):
    if request.user.perfil != 'administrador':
        raise PermissionDenied

    return render(request, 'academia/dashboard_administrador.html')


@login_required
def listar_alunos(request):
    if request.user.perfil != 'instrutor':
        raise PermissionDenied

    alunos = Usuario.objects.filter(
        perfil='aluno'
    ).order_by('first_name', 'last_name')

    return render(request, 'academia/listar_alunos.html', {
        'alunos': alunos,
        'total_alunos': alunos.count()
    })


@login_required
def detalhar_aluno(request, aluno_id):
    if request.user.perfil != 'instrutor':
        raise PermissionDenied

    aluno = get_object_or_404(
        Usuario,
        id=aluno_id,
        perfil='aluno'
    )

    historico = RegistroEvolucao.objects.filter(
        aluno=aluno
    ).order_by('-data', '-id')
    ultimo_registro = historico.first()
    fichas_treino = aluno.fichas_treino.prefetch_related(
        'exercicios'
    ).order_by('-criada_em')

    if request.method == 'POST':
        form = RegistroEvolucaoForm(request.POST)

        if form.is_valid():
            registro = form.save(commit=False)
            registro.aluno = aluno
            registro.registrado_por = request.user
            registro.save()

            return redirect(
                'detalhar_aluno',
                aluno_id=aluno.id
            )
    else:
        form = RegistroEvolucaoForm()

    return render(request, 'academia/detalhar_aluno.html', {
        'aluno': aluno,
        'historico': historico,
        'ultimo_registro': ultimo_registro,
        'fichas_treino': fichas_treino,
        'form': form
    })


@login_required
def criar_ficha_treino(request, aluno_id):
    if request.user.perfil != 'instrutor':
        raise PermissionDenied

    aluno = get_object_or_404(
        Usuario,
        id=aluno_id,
        perfil='aluno'
    )

    return render(request, 'academia/criarTreino.html', {
        'aluno': aluno,
        'save_not_ready': request.method == 'POST',
    })


@login_required
def cadastrar_aluno(request):
    if request.user.perfil != 'instrutor':
        raise PermissionDenied

    if request.method == 'POST':
        form = CadastroAlunoForm(request.POST)

        if form.is_valid():
            with transaction.atomic():
                aluno = form.save()

                RegistroEvolucao.objects.create(
                    aluno=aluno,
                    registrado_por=request.user,
                    peso_corporal=form.cleaned_data['peso_corporal']
                )

            return redirect('listar_alunos')
    else:
        form = CadastroAlunoForm()

    return render(request, 'academia/cadastrar_aluno.html', {
        'form': form
    })
