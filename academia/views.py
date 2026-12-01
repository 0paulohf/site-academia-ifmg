
from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from .models import Usuario, RegistroEvolucao, Exercicio, ExercicioTreino
from .forms import FichaTreinoForm, ExercicioTreinoForm
from django.db.models import OuterRef, Prefetch, Subquery

from .forms import (
    CadastroAlunoForm,
    RegistroEvolucaoForm,
)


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

    # A semana aparece no painel de domingo a sábado.
    nomes_dos_dias = (
        'Domingo', 'Segunda-feira', 'Terça-feira', 'Quarta-feira',
        'Quinta-feira', 'Sexta-feira', 'Sábado',
    )

    dias_semana = []
    for nome in nomes_dos_dias:
        dias_semana.append({
            'nome': nome,
            'letra': nome[0],
            'presente': False,  # Até ligar o painel aos registros de presença.
        })

    return render(request, 'academia/dashboard_aluno.html', {
        'dias_semana': dias_semana,
    })


@login_required
def listar_treinos(request):
    if request.user.perfil != 'aluno':
        raise PermissionDenied

    # As fichas atuais identificam o exercício pelo nome salvo pelo professor.
    video_do_catalogo = Exercicio.objects.filter(
        nome__iexact=OuterRef('nome')
    ).order_by('id').values('video_caminho')[:1]

    exercicios_com_video = ExercicioTreino.objects.annotate(
        video_caminho=Subquery(video_do_catalogo)
    )

    # Carrega somente as fichas do aluno conectado.
    fichas = request.user.fichas_treino.prefetch_related(
        Prefetch('exercicios', queryset=exercicios_com_video)
    ).order_by('-criada_em')

    return render(request, 'academia/treinos.html', {'workouts': fichas})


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

    aluno = get_object_or_404(Usuario, id=aluno_id, perfil='aluno')
    erros = []

    if request.method == 'POST':
        dados = request.POST.copy()

        # A divisão personalizada vem do campo exibido ao escolher "Outra".
        if dados.get('divisao') == 'Outra':
            dados['divisao'] = dados.get('divisao_personalizada', '').strip()

        form_ficha = FichaTreinoForm(dados)
        if not form_ficha.is_valid():
            for campo, mensagens in form_ficha.errors.items():
                erros.append(f'Ficha — {campo}: {" ".join(mensagens)}')

        # Cada campo tem uma lista com um valor por exercício, na ordem da tela.
        campos = ('nome', 'series', 'repeticoes', 'carga', 'intervalo', 'orientacao')
        colunas = {
            campo: dados.getlist(f'exercicio_{campo}')
            for campo in campos
        }
        quantidade = len(colunas['nome'])
        formularios = []

        if not 1 <= quantidade <= 20:
            erros.append('Informe entre 1 e 20 exercícios.')
        elif any(len(valores) != quantidade for valores in colunas.values()):
            erros.append('Os campos dos exercícios chegaram incompletos.')
        else:
            for indice in range(quantidade):
                linha = {campo: valores[indice] for campo, valores in colunas.items()}
                form_exercicio = ExercicioTreinoForm(linha)

                if form_exercicio.is_valid():
                    formularios.append(form_exercicio)
                else:
                    for campo, mensagens in form_exercicio.errors.items():
                        erros.append(
                            f'Exercício {indice + 1} — {campo}: {" ".join(mensagens)}'
                        )

        if not erros:
            # A ficha e todos os exercícios são gravados na mesma transação.
            with transaction.atomic():
                ficha = form_ficha.save(commit=False)
                ficha.aluno = aluno
                ficha.criada_por = request.user
                ficha.save()

                for formulario in formularios:
                    exercicio = formulario.save(commit=False)
                    exercicio.ficha = ficha
                    exercicio.save()

            return redirect('detalhar_aluno', aluno_id=aluno.id)

    return render(request, 'academia/criarTreino.html', {
        'aluno': aluno,
        'nomes_exercicios': Exercicio.objects.order_by('nome').values_list('nome', flat=True),
        'erros': erros,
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
