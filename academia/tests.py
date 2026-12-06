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


class PerfilAlunoTests(TestCase):
    def setUp(self):
        self.aluno = Usuario.objects.create_user(
            identificador='aluno-perfil',
            password='StudentPass-2026!',
            perfil='aluno',
            first_name='Joana',
            last_name='Pereira',
            idade=22,
            sexo='feminino',
        )
        self.client.force_login(self.aluno)

    def test_profile_displays_student_details_and_latest_weight(self):
        RegistroEvolucao.objects.create(
            aluno=self.aluno,
            registrado_por=self.aluno,
            peso_corporal='64.25',
        )

        response = self.client.get(reverse('meu_progresso'))

        self.assertContains(response, 'Meu perfil')
        self.assertContains(response, 'Joana Pereira')
        self.assertContains(response, '22 anos')
        self.assertContains(response, 'Feminino')
        self.assertContains(response, '64.25 kg')

    def test_student_can_save_weight_to_evolution_history(self):
        response = self.client.post(
            reverse('meu_progresso'),
            {'peso_corporal': '63.50'},
        )

        self.assertRedirects(response, reverse('meu_progresso'))
        registro = RegistroEvolucao.objects.get(aluno=self.aluno)
        self.assertEqual(registro.peso_corporal, '63.50')
        self.assertEqual(registro.registrado_por, self.aluno)

    def test_non_student_cannot_access_student_profile(self):
        professor = Usuario.objects.create_user(
            identificador='professor-perfil',
            password='InstructorPass-2026!',
            perfil='instrutor',
        )
        self.client.force_login(professor)

        response = self.client.get(reverse('meu_progresso'))

        self.assertEqual(response.status_code, 403)


class DashboardAdministradorTests(TestCase):
    def setUp(self):
        self.administrador = Usuario.objects.create_user(
            identificador='admin-painel',
            password='AdminPass-2026!',
            perfil='administrador',
        )
        self.instrutor = Usuario.objects.create_user(
            identificador='instrutor-admin',
            password='InstructorPass-2026!',
            perfil='instrutor',
            first_name='Paula',
            last_name='Mendes',
            email='paula.mendes@example.com',
        )
        self.aluno = Usuario.objects.create_user(
            identificador='aluno-admin',
            password='StudentPass-2026!',
            perfil='aluno',
            first_name='Lucas',
            last_name='Oliveira',
        )
        self.client.force_login(self.administrador)

    def test_dashboard_links_to_student_actions_and_disables_instructor_creation(self):
        response = self.client.get(reverse('painel_administrador'))

        self.assertContains(response, reverse('cadastrar_aluno'))
        self.assertContains(response, reverse('listar_alunos'))
        self.assertContains(response, reverse('listar_instrutores'))
        self.assertContains(response, 'Cadastrar instrutor')
        self.assertContains(response, 'disabled')

    def test_administrator_can_list_and_view_instructor_details(self):
        response = self.client.get(reverse('listar_instrutores'))

        self.assertContains(response, 'Paula Mendes')
        self.assertContains(
            response,
            reverse('detalhar_instrutor', args=[self.instrutor.id]),
        )

        response = self.client.get(
            reverse('detalhar_instrutor', args=[self.instrutor.id])
        )

        self.assertContains(response, 'Dados do instrutor')
        self.assertContains(response, 'paula.mendes@example.com')
        self.assertContains(response, 'instrutor-admin')
        self.assertNotContains(response, 'Ficha de treino')
        self.assertNotContains(response, 'name="password"')

    def test_instructor_data_pages_are_admin_only(self):
        self.client.force_login(self.instrutor)

        self.assertEqual(
            self.client.get(reverse('listar_instrutores')).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(
                reverse('detalhar_instrutor', args=[self.instrutor.id])
            ).status_code,
            403,
        )

    def test_instructor_detail_does_not_display_student_accounts(self):
        response = self.client.get(
            reverse('detalhar_instrutor', args=[self.aluno.id])
        )

        self.assertEqual(response.status_code, 404)

    def test_administrator_can_access_students_and_view_profiles_read_only(self):
        self.assertEqual(
            self.client.get(reverse('listar_alunos')).status_code,
            200,
        )
        response = self.client.get(
            reverse('detalhar_aluno', args=[self.aluno.id])
        )

        self.assertContains(response, 'Lucas Oliveira')
        self.assertNotContains(response, 'name="peso_corporal"')
        self.assertNotContains(
            response,
            reverse('criar_ficha_treino', args=[self.aluno.id]),
        )

        post_response = self.client.post(
            reverse('detalhar_aluno', args=[self.aluno.id]),
            {'peso_corporal': '70.00'},
        )
        self.assertEqual(post_response.status_code, 403)

    def test_administrator_can_register_student(self):
        response = self.client.post(reverse('cadastrar_aluno'), {
            'identificador': 'aluno-criado-pelo-admin',
            'first_name': 'Ana',
            'last_name': 'Silva',
            'email': 'ana.admin@example.com',
            'idade': '20',
            'sexo': 'feminino',
            'altura': '1.70',
            'peso_corporal': '62.50',
            'password1': 'StudentPass-2026!',
            'password2': 'StudentPass-2026!',
        })

        self.assertRedirects(response, reverse('listar_alunos'))
        aluno_criado = Usuario.objects.get(
            identificador='aluno-criado-pelo-admin'
        )
        self.assertTrue(
            RegistroEvolucao.objects.filter(
                aluno=aluno_criado,
                registrado_por=self.administrador,
                peso_corporal='62.50',
            ).exists()
        )
