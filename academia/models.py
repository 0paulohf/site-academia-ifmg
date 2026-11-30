
from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager


class UsuarioManager(BaseUserManager):
    def create_user(self, identificador, password=None, **extra_fields):
        if not identificador:
            raise ValueError('O identificador é obrigatório.')

        user = self.model(identificador=identificador, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, identificador, password=None, **extra_fields):
        extra_fields.setdefault('is_staff', True)
        extra_fields.setdefault('is_superuser', True)
        extra_fields.setdefault('is_active', True)
        extra_fields.setdefault('perfil', 'administrador')

        if extra_fields.get('is_staff') is not True:
            raise ValueError('Superusuário precisa ter is_staff=True.')

        if extra_fields.get('is_superuser') is not True:
            raise ValueError('Superusuário precisa ter is_superuser=True.')

        return self.create_user(identificador, password, **extra_fields)


class Usuario(AbstractUser):
    username = None

    identificador = models.CharField(
        max_length=50,
        unique=True
    )

    PERFIS = [
        ('aluno', 'Aluno'),
        ('instrutor', 'Professor'),
        ('administrador', 'Administrador'),
    ]

    perfil = models.CharField(
        max_length=20,
        choices=PERFIS,
        default='aluno'
    )

    objects = UsuarioManager()

    USERNAME_FIELD = 'identificador'
    REQUIRED_FIELDS = []
    
    SEXO_CHOICES = [
        ('masculino', 'Masculino'),
        ('feminino', 'Feminino'),
        ('outro', 'Outro'),
        ('nao_informado', 'Prefiro não informar'),
    ]

    idade = models.PositiveSmallIntegerField(
        null=True,
        blank=True
    )

    sexo = models.CharField(
        max_length=20,
        choices=SEXO_CHOICES,
        null=True,
        blank=True
    )

    altura = models.DecimalField(
        max_digits=3,
        decimal_places=2,
        null=True,
        blank=True
    )


class RegistroEvolucao(models.Model):
    aluno = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name='registros_evolucao'
    )

    registrado_por = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name='evolucoes_registradas'
    )

    data = models.DateField(auto_now_add=True)

    peso_corporal = models.DecimalField(
        max_digits=5,
        decimal_places=2
    )

    observacoes = models.TextField(
        blank=True,
        null=True
    )

    def __str__(self):
        return f'{self.aluno.identificador} - {self.peso_corporal} kg'


class FichaTreino(models.Model):
    aluno = models.ForeignKey(
        Usuario,
        on_delete=models.CASCADE,
        related_name='fichas_treino'
    )

    criada_por = models.ForeignKey(
        Usuario,
        on_delete=models.PROTECT,
        related_name='fichas_treino_criadas'
    )

    titulo = models.CharField(max_length=100)
    objetivo = models.CharField(max_length=200)
    divisao = models.CharField(max_length=50)
    orientacoes = models.TextField(blank=True)
    criada_em = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'{self.titulo} - {self.aluno.identificador}'


class ExercicioTreino(models.Model):
    ficha = models.ForeignKey(
        FichaTreino,
        on_delete=models.CASCADE,
        related_name='exercicios'
    )

    nome = models.CharField(max_length=100)
    series = models.PositiveSmallIntegerField()
    repeticoes = models.CharField(max_length=30)
    carga = models.CharField(max_length=30, blank=True)
    intervalo = models.CharField(max_length=30, blank=True)
    orientacao = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ('id',)

    def __str__(self):
        return self.nome


# Catálogo de exercícios disponíveis para montar as fichas de treino.
class Exercicio(models.Model):
    # Cada variação tem seu próprio ID, como rosca com barra e rosca com halteres.
    id = models.AutoField(primary_key=True)

    # Nome usado na busca. O unique impede o cadastro de nomes repetidos.
    nome = models.CharField(max_length=100, unique=True)

    # A descrição é opcional e pode ser preenchida depois.
    descricao = models.TextField(blank=True, null=True)

    # O arquivo fica na pasta de mídia. O banco guarda o caminho até ele.
    video_caminho = models.CharField(max_length=255, blank=True, null=True)

    # Permite buscar exercícios por grupo muscular, como bíceps ou quadríceps.
    grupo_muscular_principal = models.CharField(
        max_length=80, blank=True, null=True
    )

    class Meta:
        # A tabela foi criada pelo script SQL, que cuida da sua estrutura.
        managed = False

        # Nome do esquema e da tabela que o Django deve acessar no PostgreSQL.
        db_table = '"academia_modelo"."exercicio"'

    def __str__(self):
        # Mostra o nome do exercício ao usar print() no shell.
        return self.nome