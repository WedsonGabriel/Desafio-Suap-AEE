from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand
from django.db import transaction

from aee.models import Estudante


class Command(BaseCommand):
    help = 'Cria os usuários, grupos e estudantes de demonstração da AEE.'

    @transaction.atomic
    def handle(self, *args, **options):
        grupos = {
            nome: Group.objects.get_or_create(name=nome)[0]
            for nome in ('equipe_aee', 'coordenacao_aee', 'docente')
        }
        papeis = {
            'aee1': grupos['equipe_aee'],
            'coord1': grupos['coordenacao_aee'],
            'prof1': grupos['docente'],
            'prof2': grupos['docente'],
        }

        User = get_user_model()
        usuarios = {}
        for username, grupo in papeis.items():
            usuario, _ = User.objects.get_or_create(username=username)
            usuario.set_password('prova123')
            usuario.save()
            usuario.groups.set([grupo])
            usuarios[username] = usuario

        estudantes = [
            {
                'matricula': '20261014040018',
                'nome': 'Ana Beatriz Lima',
                'data_nascimento': date(2010, 3, 14),
                'curso': 'Ensino Fundamental',
                'necessidade': Estudante.Necessidade.TEA,
                'ativo': True,
            },
            {
                'matricula': '20261014040019',
                'nome': 'Bruno Costa Silva',
                'data_nascimento': date(2009, 7, 22),
                'curso': 'Ensino Fundamental',
                'necessidade': Estudante.Necessidade.DEFICIENCIA_AUDITIVA,
                'ativo': True,
            },
            {
                'matricula': '20261014040020',
                'nome': 'Camila Rocha Alves',
                'data_nascimento': date(2011, 1, 9),
                'curso': 'Ensino Fundamental',
                'necessidade': Estudante.Necessidade.DEFICIENCIA_VISUAL,
                'ativo': True,
            },
            {
                'matricula': '20261014040021',
                'nome': 'Diego Martins Souza',
                'data_nascimento': date(2008, 11, 5),
                'curso': 'Ensino Médio',
                'necessidade': Estudante.Necessidade.DEFICIENCIA_FISICA,
                'ativo': True,
            },
            {
                'matricula': '20261014040022',
                'nome': 'Elisa Nunes Ferreira',
                'data_nascimento': date(2010, 9, 30),
                'curso': 'Ensino Fundamental',
                'necessidade': Estudante.Necessidade.ALTAS_HABILIDADES,
                'ativo': False,
            },
        ]

        registros = []
        for dados in estudantes:
            matricula = dados.pop('matricula')
            estudante, _ = Estudante.objects.update_or_create(
                matricula=matricula,
                defaults=dados,
            )
            estudante.docentes.clear()
            registros.append(estudante)

        registros[0].docentes.add(usuarios['prof1'])
        for estudante in registros[1:]:
            estudante.docentes.add(usuarios['prof2'])

        self.stdout.write(self.style.SUCCESS(
            'Dados criados: 4 usuários, 3 grupos e 5 estudantes.'
        ))