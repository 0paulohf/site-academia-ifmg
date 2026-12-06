from django.contrib.auth.decorators import login_required
from django.contrib.auth.views import LoginView
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from .forms import (
    FichaTreinoForm,
    ExercicioTreinoForm,
    CadastroAlunoForm,
    RegistroEvolucaoForm,
    CadastroInstrutorForm,
    CadastroExercicioForm,
)
from django.db.models import OuterRef, Prefetch, Subquery
from django.utils import timezone
from django.utils.text import get_valid_filename
from django.views.decorators.http import require_POST, require_safe
from datetime import timedelta
from decimal import Decimal, InvalidOperation
from django import forms
from django.contrib import messages
from pathlib import PurePosixPath
from django.http import FileResponse, Http404
from django.views.decorators.cache import never_cache
from .models import (
    Usuario,
    RegistroEvolucao,
    Exercicio,
    ExercicioTreino,
    Presenca,
    SessaoTreino,
    AlteracaoCarga,
    ExecucaoSerie,
)
from django.core.paginator import Paginator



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

    hoje = timezone.localdate()
    domingo = hoje - timedelta(days=(hoje.weekday() + 1) % 7)
    sabado = domingo + timedelta(days=6)

    # Busca de uma vez as presenças do aluno na semana atual.
    datas_com_presenca = set(
        Presenca.objects.filter(
            aluno=request.user,
            data__range=(domingo, sabado),
        ).values_list('data', flat=True)
    )

    nomes_dos_dias = (
        'Domingo', 'Segunda-feira', 'Terça-feira', 'Quarta-feira',
        'Quinta-feira', 'Sexta-feira', 'Sábado',
    )

    dias_semana = []
    for indice, nome in enumerate(nomes_dos_dias):
        data_do_dia = domingo + timedelta(days=indice)
        dias_semana.append({
            'nome': nome,
            'letra': nome[0],
            'hoje': data_do_dia == hoje,
            'presente': data_do_dia in datas_com_presenca,
        })

    return render(request, 'academia/dashboard_aluno.html', {
        'dias_semana': dias_semana,
    })

@login_required
def listar_treinos(request):
    if request.user.perfil != 'aluno':
        raise PermissionDenied

    ultima_sessao = SessaoTreino.objects.filter(
        ficha_id=OuterRef('pk'),
        status=SessaoTreino.Status.CONCLUIDA,
    ).order_by('-data_hora_fim')

    fichas = request.user.fichas_treino.annotate(
        last_executed=Subquery(ultima_sessao.values('data_hora_fim')[:1]),
    ).order_by('-criada_em')

    return render(request, 'academia/treinos.html', {'workouts': fichas})

@login_required
def historico_treinos(request):
    if request.user.perfil != 'aluno':
        raise PermissionDenied

    sessoes = SessaoTreino.objects.filter(
        ficha__aluno=request.user,
        status=SessaoTreino.Status.CONCLUIDA
    ).select_related(
        'ficha'
    ).prefetch_related(
        'series_executadas__exercicio_treino'
    ).order_by(
        '-data_hora_fim'
    )

    return render(
        request,
        'academia/historico_treinos.html',
        {'sessoes': sessoes}
    )



@login_required
def ficha_treino_aluno(request, ficha_id):
    if request.user.perfil != 'aluno':
        raise PermissionDenied

    # Busca os vídeos do mesmo jeito que a lista atual.
    video_do_catalogo = Exercicio.objects.filter(
        nome__iexact=OuterRef('nome')
    ).order_by('id').values('video_caminho')[:1]

    exercicios_com_video = ExercicioTreino.objects.annotate(
        video_caminho=Subquery(video_do_catalogo)
    )

    # Só permite abrir fichas do aluno logado.
    fichas_do_aluno = request.user.fichas_treino.prefetch_related(
        Prefetch('exercicios', queryset=exercicios_com_video)
    )
    ficha = get_object_or_404(fichas_do_aluno, pk=ficha_id)

    # Busca a sessão aberta apenas da ficha que o aluno está vendo.
    sessao_aberta = ficha.sessoes.filter(
        status=SessaoTreino.Status.EM_ANDAMENTO,
    ).first()

    if sessao_aberta:
        execucoes = {
            (execucao.exercicio_treino_id, execucao.numero_serie): execucao
            for execucao in ExecucaoSerie.objects.filter(
                sessao=sessao_aberta
            )
        }

        for exercicio in ficha.exercicios.all():
            exercicio.series_para_registro = [
                {
                    'numero': numero,
                    'execucao': execucoes.get((exercicio.pk, numero))
                }
                for numero in range(1, exercicio.series + 1)
            ]

    return render(
        request,
        'academia/ficha_treino_aluno.html',
        {'workout': ficha, 'sessao_aberta': sessao_aberta},
    )


@login_required
@require_POST
def iniciar_treino(request, ficha_id):
    if request.user.perfil != 'aluno':
        raise PermissionDenied

    # Só permite iniciar uma ficha do aluno logado.
    ficha = get_object_or_404(request.user.fichas_treino, pk=ficha_id)

    with transaction.atomic():
        # Reaproveita a sessão se o treino já estiver em andamento.
        sessao, criada = SessaoTreino.objects.get_or_create(
            ficha=ficha,
            status=SessaoTreino.Status.EM_ANDAMENTO,
        )

        if criada:
            inicio_local = timezone.localtime(sessao.data_hora_inicio)
            Presenca.objects.get_or_create(
                aluno=request.user,
                data=inicio_local.date(),
                defaults={'horario_entrada': inicio_local.time()},
            )

    return redirect('ficha_treino_aluno', ficha_id=ficha.pk)


@login_required
@require_POST
def salvar_carga(request, ficha_id, sessao_id, exercicio_id):
    if request.user.perfil != 'aluno':
        raise PermissionDenied

    ficha = get_object_or_404(request.user.fichas_treino, pk=ficha_id)

    campo_carga = forms.DecimalField(
        min_value=Decimal('0'),
        max_digits=6,
        decimal_places=2,
    )
    try:
        carga_nova = campo_carga.clean(request.POST.get('carga'))
    except ValidationError:
        messages.error(request, 'Informe uma carga de 0 a 9999,99 kg, com até duas casas decimais.')
        return redirect('ficha_treino_aluno', ficha_id=ficha.pk)

    with transaction.atomic():
        # Confere a sessão e o exercício antes de escrever no banco.
        sessao = get_object_or_404(
            ficha.sessoes.select_for_update(),
            pk=sessao_id,
            status=SessaoTreino.Status.EM_ANDAMENTO,
        )
        exercicio = get_object_or_404(
            ficha.exercicios.select_for_update(),
            pk=exercicio_id,
        )

        carga_anterior = exercicio.carga

        # Trata 25, 25.0 e 25,00 como a mesma carga.
        try:
            carga_igual = Decimal(carga_anterior.strip().replace(',', '.')) == carga_nova
        except InvalidOperation:
            carga_igual = False

        if not carga_igual:
            exercicio.carga = format(carga_nova.normalize(), 'f')
            exercicio.save(update_fields=['carga'])

            AlteracaoCarga.objects.create(
                sessao=sessao,
                exercicio_treino=exercicio,
                carga_anterior=carga_anterior,
                carga_nova_kg=carga_nova,
            )

    if carga_igual:
        messages.info(request, 'Essa carga já está na ficha.')
    else:
        messages.success(request, 'Carga atualizada na ficha.')

    return redirect('ficha_treino_aluno', ficha_id=ficha.pk)

@login_required
@require_POST
def registrar_serie(request, ficha_id, sessao_id, exercicio_id):
    if request.user.perfil != 'aluno':
        raise PermissionDenied

    ficha = get_object_or_404(
        request.user.fichas_treino,
        pk=ficha_id
    )

    try:
        numero_serie = forms.IntegerField(
            min_value=1
        ).clean(request.POST.get('numero_serie'))

        repeticoes = forms.IntegerField(
            min_value=0
        ).clean(request.POST.get('repeticoes_realizadas'))

        carga = forms.DecimalField(
            min_value=Decimal('0'),
            max_value=Decimal('9999.99'),
            max_digits=6,
            decimal_places=2
        ).clean(request.POST.get('carga_utilizada'))

    except ValidationError:
        messages.error(request, 'Confira os valores informados para a série.')
        return redirect('ficha_treino_aluno', ficha_id=ficha.pk)

    with transaction.atomic():
        sessao = get_object_or_404(
            ficha.sessoes.select_for_update(),
            pk=sessao_id,
            status=SessaoTreino.Status.EM_ANDAMENTO
        )

        exercicio = get_object_or_404(
            ficha.exercicios,
            pk=exercicio_id
        )

        if numero_serie > exercicio.series:
            messages.error(request, 'O número da série ultrapassa o total previsto.')
            return redirect('ficha_treino_aluno', ficha_id=ficha.pk)

        if ExecucaoSerie.objects.filter(
            sessao=sessao,
            exercicio_treino=exercicio,
            numero_serie=numero_serie
        ).exists():
            messages.error(request, 'Essa série já foi registrada.')
            return redirect('ficha_treino_aluno', ficha_id=ficha.pk)

        ExecucaoSerie.objects.create(
            sessao=sessao,
            exercicio_treino=exercicio,
            numero_serie=numero_serie,
            repeticoes_realizadas=repeticoes,
            carga_utilizada=carga
        )

    messages.success(request, f'Série {numero_serie} registrada com sucesso.')

    return redirect('ficha_treino_aluno', ficha_id=ficha.pk)

@login_required
@require_POST
def finalizar_treino(request, ficha_id, sessao_id):
    if request.user.perfil != 'aluno':
        raise PermissionDenied

    ficha = get_object_or_404(request.user.fichas_treino, pk=ficha_id)

    campo_borg = forms.IntegerField(required=False, min_value=0, max_value=10)
    try:
        esforco = campo_borg.clean(request.POST.get('esforco_borg_cr10'))
    except ValidationError:
        messages.error(request, 'Informe um esforço inteiro de 0 a 10.')
        return redirect('ficha_treino_aluno', ficha_id=ficha.pk)

    # Atualiza somente a sessão aberta desta ficha.
    sessoes_atualizadas = ficha.sessoes.filter(
        pk=sessao_id,
        status=SessaoTreino.Status.EM_ANDAMENTO,
    ).update(
        status=SessaoTreino.Status.CONCLUIDA,
        data_hora_fim=timezone.now(),
        esforco_borg_cr10=esforco,
        feedback_aluno=request.POST.get('feedback_aluno', '').strip(),
    )

    if sessoes_atualizadas:
        messages.success(request, 'Treino finalizado.')
    else:
        messages.info(request, 'Essa sessão já não está em andamento.')

    return redirect('ficha_treino_aluno', ficha_id=ficha.pk)

@login_required
def meu_progresso(request):
    if request.user.perfil != 'aluno':
        raise PermissionDenied

    historico = RegistroEvolucao.objects.filter(
        aluno=request.user
    ).order_by('-data', '-id')
    ultimo_registro = historico.first()

    if request.method == 'POST':
        form = RegistroEvolucaoForm(request.POST)

        if form.is_valid():
            registro = form.save(commit=False)
            registro.aluno = request.user
            registro.registrado_por = request.user
            registro.save()
            messages.success(request, 'Seu peso foi atualizado.')

            return redirect('meu_progresso')
    else:
        form = RegistroEvolucaoForm()

    return render(request, 'academia/meuProgresso.html', {
        'aluno': request.user,
        'ultimo_registro': ultimo_registro,
        'form': form,
    })

@login_required
@require_POST
def salvar_foto_perfil(request):
    destinos = {
        'aluno': 'meu_progresso',
        'instrutor': 'painel_instrutor',
        'administrador': 'painel_administrador',
    }
    destino = destinos.get(request.user.perfil)
    if destino is None:
        raise PermissionDenied

    arquivo = request.FILES.get('foto')

    
    if arquivo is not None and arquivo.size > 5 * 1024 * 1024:
        messages.error(request, 'Escolha uma imagem de até 5 MB.')
        return redirect(destino)

    try:
        foto = forms.ImageField().clean(arquivo)
    except ValidationError:
        messages.error(request, 'Selecione uma imagem válida em JPG ou PNG.')
        return redirect(destino)

    extensoes = {'JPEG': 'jpg', 'PNG': 'png'}
    extensao = extensoes.get(foto.image.format)
    if extensao is None:
        messages.error(request, 'Envie uma imagem em JPG ou PNG.')
        return redirect(destino)

    with transaction.atomic():
        usuario = Usuario.objects.select_for_update().get(pk=request.user.pk)
        foto_anterior = usuario.foto_perfil.name
        armazenamento = usuario.foto_perfil.storage

        # Usa o identificador da conta logada e a extensão da imagem validada.
        nome = get_valid_filename(f'foto.{usuario.identificador}.{extensao}')
        usuario.foto_perfil.save(f'{usuario.pk}/{nome}', foto, save=False)
        usuario.save(update_fields=['foto_perfil'])

        # Remove a foto anterior depois que o novo caminho foi salvo no banco.
        if foto_anterior and foto_anterior != usuario.foto_perfil.name:
            transaction.on_commit(
                lambda: armazenamento.delete(foto_anterior),
                robust=True,
            )

    messages.success(request, 'Sua foto foi atualizada.')
    return redirect(destino)


@login_required
@require_safe
@never_cache
def foto_perfil(request):
    foto = request.user.foto_perfil
    if not foto:
        raise Http404

    try:
        arquivo = foto.open('rb')
    except FileNotFoundError:
        raise Http404 from None

    extensao = PurePosixPath(foto.name).suffix
    return FileResponse(arquivo, filename=f'foto-perfil{extensao}')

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
def gerenciar_exercicios(request):
    if request.user.perfil != 'administrador':
        raise PermissionDenied

    if request.method == 'POST':
        form = CadastroExercicioForm(request.POST)

        if form.is_valid():
            form.save()
            messages.success(request, 'Exercício cadastrado com sucesso.')
            return redirect('gerenciar_exercicios')
    else:
        form = CadastroExercicioForm()

    exercicios = Exercicio.objects.order_by('grupo_muscular_principal', 'nome')

    return render(
        request,
        'academia/gerenciar_exercicios.html',
        {
            'form': form,
            'exercicios': exercicios,
        },
    )


@login_required
def listar_presencas(request):
    if request.user.perfil != 'administrador':
        raise PermissionDenied

    presencas = Presenca.objects.select_related('aluno').order_by(
        '-data', '-horario_entrada', '-pk',
    )
    pagina = Paginator(presencas, 25).get_page(request.GET.get('pagina'))

    return render(
        request,
        'academia/listar_presencas.html',
        {'pagina': pagina},
    )


@login_required
def listar_alunos(request):
    if request.user.perfil not in ('instrutor', 'administrador'):
        raise PermissionDenied

    alunos = Usuario.objects.filter(
        perfil='aluno'
    ).order_by('first_name', 'last_name')

    return render(request, 'academia/listar_alunos.html', {
        'alunos': alunos,
        'total_alunos': alunos.count()
    })


@login_required
def listar_instrutores(request):
    if request.user.perfil != 'administrador':
        raise PermissionDenied

    instrutores = Usuario.objects.filter(
        perfil='instrutor'
    ).order_by('first_name', 'last_name', 'identificador')

    return render(request, 'academia/listar_instrutores.html', {
        'instrutores': instrutores,
        'total_instrutores': instrutores.count(),
    })


@login_required
def detalhar_instrutor(request, instrutor_id):
    if request.user.perfil != 'administrador':
        raise PermissionDenied

    instrutor = get_object_or_404(
        Usuario,
        id=instrutor_id,
        perfil='instrutor',
    )

    return render(request, 'academia/detalhar_instrutor.html', {
        'instrutor': instrutor,
    })


@login_required
def detalhar_aluno(request, aluno_id):
    if request.user.perfil not in ('instrutor', 'administrador'):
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
        if request.user.perfil != 'instrutor':
            raise PermissionDenied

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
    if request.user.perfil not in ('instrutor', 'administrador'):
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

@login_required
def cadastrar_instrutor(request):
    if request.user.perfil != 'administrador':
        raise PermissionDenied

    if request.method == 'POST':
        form = CadastroInstrutorForm(request.POST)
        if form.is_valid():
            instrutor = form.save(commit=False)
            instrutor.perfil = 'instrutor'
            instrutor.save()

            messages.success(request, 'Instrutor cadastrado com sucesso.')
            return redirect('cadastrar_instrutor')
    else:
        form = CadastroInstrutorForm()

    return render(request, 'academia/cadastrar_instrutor.html', {'form': form})