from django.test import TestCase
from django.urls import reverse

from .models import RegistroEvolucao, Usuario


class DashboardInstrutorTests(TestCase):
    def setUp(self):
        self.instrutor = Usuario.objects.create_user(
            identificador='professor-dashboard',
            password='InstructorPass-2026!',
            perfil='instrutor'
        )
        self.client.force_login(self.instrutor)

    def test_dashboard_has_logout_button_and_logout_returns_to_login(self):
        response = self.client.get(reverse('painel_instrutor'))
        self.assertContains(response, reverse('logout'))
        self.assertContains(response, 'Sair')

        response = self.client.post(reverse('logout'))

        self.assertRedirects(response, reverse('login'))
        self.assertNotIn('_auth_user_id', self.client.session)


class CadastroAlunoTests(TestCase):
    def setUp(self):
        self.instrutor = Usuario.objects.create_user(
            identificador='professor-teste',
            password='InstructorPass-2026!',
            perfil='instrutor'
        )
        self.client.force_login(self.instrutor)

    def test_registration_form_includes_name_and_password_confirmation_fields(self):
        response = self.client.get(reverse('cadastrar_aluno'))

        self.assertContains(response, 'name="first_name"')
        self.assertContains(response, 'name="last_name"')
        self.assertContains(response, 'name="password1"')
        self.assertContains(response, 'name="password2"')

    def test_form_submission_saves_student_and_initial_progress(self):
        response = self.client.post(reverse('cadastrar_aluno'), {
            'identificador': 'matricula-teste-001',
            'first_name': 'Ana',
            'last_name': 'Silva',
            'email': 'ana.silva@example.com',
            'idade': '20',
            'sexo': 'feminino',
            'altura': '1.70',
            'peso_corporal': '62.50',
            'password1': 'StudentPass-2026!',
            'password2': 'StudentPass-2026!',
        })

        self.assertRedirects(response, reverse('listar_alunos'))

        aluno = Usuario.objects.get(identificador='matricula-teste-001')
        self.assertEqual(aluno.perfil, 'aluno')
        self.assertEqual(aluno.first_name, 'Ana')
        self.assertEqual(aluno.last_name, 'Silva')
        self.assertTrue(aluno.check_password('StudentPass-2026!'))
        self.assertTrue(
            RegistroEvolucao.objects.filter(
                aluno=aluno,
                registrado_por=self.instrutor,
                peso_corporal='62.50'
            ).exists()
        )

    def test_password_confirmation_must_match(self):
        response = self.client.post(reverse('cadastrar_aluno'), {
            'identificador': 'matricula-senha-invalida',
            'first_name': 'Ana',
            'last_name': 'Silva',
            'email': 'ana.silva@example.com',
            'idade': '20',
            'sexo': 'feminino',
            'altura': '1.70',
            'peso_corporal': '62.50',
            'password1': 'StudentPass-2026!',
            'password2': 'DifferentPass-2026!',
        })

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context['form'].errors['password2'])
        self.assertFalse(
            Usuario.objects.filter(
                identificador='matricula-senha-invalida'
            ).exists()
        )


class DetalharAlunoTests(TestCase):
    def setUp(self):
        self.instrutor = Usuario.objects.create_user(
            identificador='professor-detalhe',
            password='InstructorPass-2026!',
            perfil='instrutor'
        )
        self.aluno = Usuario.objects.create_user(
            identificador='aluno-detalhe',
            password='StudentPass-2026!',
            perfil='aluno',
            first_name='Maria',
            last_name='Souza',
            email='maria@example.com',
            idade=21,
            sexo='feminino',
            altura='1.65'
        )
        self.client.force_login(self.instrutor)

    def test_detail_shows_student_and_weight_history_and_saves_new_weight(self):
        RegistroEvolucao.objects.create(
            aluno=self.aluno,
            registrado_por=self.instrutor,
            peso_corporal='60.00'
        )

        response = self.client.get(
            reverse('detalhar_aluno', args=[self.aluno.id])
        )
        self.assertContains(response, 'Maria Souza')
        self.assertContains(response, '60,00 kg')

        response = self.client.post(
            reverse('detalhar_aluno', args=[self.aluno.id]),
            {'peso_corporal': '58.50', 'observacoes': 'Nova medição'}
        )

        self.assertRedirects(
            response,
            reverse('detalhar_aluno', args=[self.aluno.id])
        )
        self.assertEqual(
            RegistroEvolucao.objects.filter(aluno=self.aluno).count(),
            2
        )
        self.assertContains(
            self.client.get(reverse('detalhar_aluno', args=[self.aluno.id])),
            '58,50 kg'
        )

    def test_workout_page_is_functional_without_saving_yet(self):
        detail = self.client.get(
            reverse('detalhar_aluno', args=[self.aluno.id])
        )
        self.assertContains(
            detail,
            reverse('criar_ficha_treino', args=[self.aluno.id])
        )

        url = reverse('criar_ficha_treino', args=[self.aluno.id])
        response = self.client.get(url)
        self.assertContains(response, 'Ficha para Maria Souza')
        self.assertContains(response, 'Adicionar exercício')
        self.assertContains(response, 'js/criarTreino.js')

        response = self.client.post(url, {'titulo': 'Treino A'})
        self.assertContains(response, 'Os dados não foram armazenados.')
        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            self.aluno.fichas_treino.exists(),
        )
