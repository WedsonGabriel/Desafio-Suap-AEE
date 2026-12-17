from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models
from django.utils import timezone


class Estudante(models.Model):
    class Necessidade(models.TextChoices):
        TEA = 'TEA', 'Transtorno do Espectro Autista'
        DEFICIENCIA_AUDITIVA = 'DEFICIENCIA_AUDITIVA', 'Deficiência auditiva'
        DEFICIENCIA_FISICA = 'DEFICIENCIA_FISICA', 'Deficiência física'
        DEFICIENCIA_INTELECTUAL = 'DEFICIENCIA_INTELECTUAL', 'Deficiência intelectual'
        DEFICIENCIA_VISUAL = 'DEFICIENCIA_VISUAL', 'Deficiência visual'
        ALTAS_HABILIDADES = 'ALTAS_HABILIDADES', 'Altas habilidades/superdotação'
        OUTRA = 'OUTRA', 'Outra'

    matricula = models.CharField(
        max_length=14,
        unique=True,
        validators=[
            RegexValidator(
                regex=r'^[0-9]{4}[12][0-9]{9}$',
                message=(
                    'Use 4 dígitos para o ano, 1 ou 2 para o semestre '
                    'e mais 9 dígitos.'
                ),
            ),
        ],
    )
    nome = models.CharField(max_length=150)
    data_nascimento = models.DateField()
    curso = models.CharField(max_length=120)
    necessidade = models.CharField(max_length=40, choices=Necessidade.choices)
    ativo = models.BooleanField(default=True)
    docentes = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name='estudantes_aee',
        blank=True,
    )

    def __str__(self):
        return f'{self.matricula} - {self.nome}'

    def clean(self):
        super().clean()
        if self.data_nascimento and self.data_nascimento > timezone.localdate():
            raise ValidationError({
                'data_nascimento': 'A data de nascimento não pode ser futura.',
            })


class PEI(models.Model):
    class Situacao(models.TextChoices):
        RASCUNHO = 'RASCUNHO', 'Rascunho'
        EM_ANALISE = 'EM_ANALISE', 'Em análise'
        APROVADO = 'APROVADO', 'Aprovado'
        DEVOLVIDO = 'DEVOLVIDO', 'Devolvido'

    estudante = models.ForeignKey(
        Estudante,
        on_delete=models.CASCADE,
        related_name='peis',
    )
    periodo = models.CharField(max_length=10)
    objetivos = models.TextField()
    adaptacoes = models.TextField()
    situacao = models.CharField(
        max_length=20,
        choices=Situacao.choices,
        default=Situacao.RASCUNHO,
    )
    versao = models.PositiveIntegerField(default=1)
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='peis_criados',
    )

    def __str__(self):
        return f'PEI de {self.estudante} ({self.periodo}) v{self.versao}'


class HistoricoPEI(models.Model):
    pei = models.ForeignKey(PEI, on_delete=models.CASCADE, related_name='historico')
    situacao_anterior = models.CharField(max_length=20, choices=PEI.Situacao.choices)
    situacao_nova = models.CharField(max_length=20, choices=PEI.Situacao.choices)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='alteracoes_pei',
    )
    data_hora = models.DateTimeField(auto_now_add=True)
    justificativa = models.TextField(blank=True)

    def __str__(self):
        return f'{self.pei}: {self.situacao_anterior} -> {self.situacao_nova}'


class Acompanhamento(models.Model):
    estudante = models.ForeignKey(
        Estudante,
        on_delete=models.CASCADE,
        related_name='acompanhamentos',
    )
    data = models.DateField()
    autor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name='acompanhamentos_aee',
    )
    orientacao_pedagogica = models.TextField()
    observacao_sigilosa = models.TextField(blank=True)

    def __str__(self):
        return f'Acompanhamento de {self.estudante} em {self.data}'