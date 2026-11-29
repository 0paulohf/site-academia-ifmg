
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
        'alunos/<int:aluno_id>/',
        views.detalhar_aluno,
        name='detalhar_aluno'
    ),
    path(
        'alunos/<int:aluno_id>/fichas/criar/',
        views.criar_ficha_treino,
        name='criar_ficha_treino'
    ),
]
