
from django.urls import path
from . import views


urlpatterns = [
    path(
        'aluno/',
        views.painel_aluno,
        name='painel_aluno'
    ),
    path(
        'treinos/',
        views.listar_treinos,
        name='treinos'
    ),

    path(
        'treinos/<int:ficha_id>/',
        views.ficha_treino_aluno,
        name='ficha_treino_aluno'
    ),

    path(
        'treinos/<int:ficha_id>/iniciar/',
        views.iniciar_treino,
        name='iniciar_treino',
    ),

        path(
        'treinos/<int:ficha_id>/sessoes/<int:sessao_id>/exercicios/<int:exercicio_id>/carga/',
        views.salvar_carga,
        name='salvar_carga',
    ),

    path(
        'treinos/<int:ficha_id>/sessoes/<int:sessao_id>/finalizar/',
        views.finalizar_treino,
        name='finalizar_treino',
    ),

    path(
        'meu-progresso/',
        views.meu_progresso,
        name='meu_progresso'
    ),
    path(
        'instrutor/',
        views.painel_instrutor,
        name='painel_instrutor'
    ),
    path(
        'administrador/',
        views.painel_administrador,
        name='painel_administrador'
    ),
    path(
        'administrador/exercicios/',
        views.gerenciar_exercicios,
        name='gerenciar_exercicios',
    ),
    path(
        'cadastrar-aluno/',
        views.cadastrar_aluno,
        name='cadastrar_aluno'
    ),
    path(
        'alunos/',
        views.listar_alunos,
        name='listar_alunos'
    ),
    path(
        'administrador/instrutores/',
        views.listar_instrutores,
        name='listar_instrutores',
    ),
    path(
        'administrador/instrutores/<int:instrutor_id>/',
        views.detalhar_instrutor,
        name='detalhar_instrutor',
    ),
    path(
        'alunos/<int:aluno_id>/',
        views.detalhar_aluno,
        name='detalhar_aluno'
    ),
    path(
        'alunos/<int:aluno_id>/fichas/criar/',
        views.criar_ficha_treino,
        name='criar_ficha_treino'
    ),

    path('perfil/foto/', views.foto_perfil, name='foto_perfil'),
    path(
        'perfil/foto/salvar/',
        views.salvar_foto_perfil,
        name='salvar_foto_perfil',
    ),

    path(
        'cadastrar-instrutor/',
        views.cadastrar_instrutor,
        name='cadastrar_instrutor',
    ),
    
    path(
        'administrador/presencas/',
        views.listar_presencas,
        name='listar_presencas',
    ),
    path(
        'treinos/<int:ficha_id>/sessao/<int:sessao_id>/exercicio/<int:exercicio_id>/registrar-serie/',
        views.registrar_serie,
        name='registrar_serie'
    ),
    path(
        'historico-treinos/',
        views.historico_treinos,
        name='historico_treinos'
    ),

]
