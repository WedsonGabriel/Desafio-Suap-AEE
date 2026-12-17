from datetime import date, timedelta

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from aee.forms import EstudanteForm
from aee.models import Estudante, PEI


class IndexViewTests(TestCase):
    def test_index_returns_success(self):
        response = self.client.get(reverse('aee:index'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Aplicação AEE')


class EstudanteFormTests(TestCase):
    def dados_validos(self, **sobrescritos):
        dados = {
            'matricula': '20261014040018',
            'nome': 'Estudante de Teste',
            'data_nascimento': '2010-05-12',
            'curso': 'Ensino Fundamental',
            'necessidade': Estudante.Necessidade.TEA,
        }
        dados.update(sobrescritos)
        return dados

    def test_matricula_deve_seguir_o_formato_de_14_digitos(self):
        form = EstudanteForm(self.dados_validos(matricula='1234567890123'))

        self.assertFalse(form.is_valid())
        self.assertIn('9 dígitos', str(form.errors['matricula']))

    def test_semestre_de_ingresso_so_aceita_1_ou_2(self):
        form = EstudanteForm(self.dados_validos(matricula='20263014040018'))

        self.assertFalse(form.is_valid())
        self.assertIn('semestre', str(form.errors['matricula']))

    def test_matricula_duplicada_tem_mensagem_no_formulario(self):
        Estudante.objects.create(
            matricula='20261014040018',
            nome='Existente',
            data_nascimento=date(2010, 5, 12),
            curso='Ensino Fundamental',
            necessidade=Estudante.Necessidade.TEA,
        )
        form = EstudanteForm(self.dados_validos())

        self.assertFalse(form.is_valid())
        self.assertIn('Já existe um estudante', str(form.errors['matricula']))

    def test_data_de_nascimento_futura_e_rejeitada(self):
        data_futura = (timezone.localdate() + timedelta(days=1)).isoformat()
        form = EstudanteForm(self.dados_validos(data_nascimento=data_futura))

        self.assertFalse(form.is_valid())
        self.assertIn('não pode ser futura', str(form.errors['data_nascimento']))


class EstudanteWorkflowTests(TestCase):
    def setUp(self):
        User = get_user_model()
        equipe, _ = Group.objects.get_or_create(name='equipe_aee')
        self.usuario_equipe = User.objects.create_user(username='membro_aee', password='senha')
        self.usuario_equipe.groups.add(equipe)
        self.usuario_externo = User.objects.create_user(username='externo', password='senha')
        self.client.force_login(self.usuario_equipe)

    def dados_validos(self, matricula='20261014040018', **sobrescritos):
        dados = {
            'matricula': matricula,
            'nome': 'Estudante de Teste',
            'data_nascimento': '2010-05-12',
            'curso': 'Ensino Fundamental',
            'necessidade': Estudante.Necessidade.TEA,
        }
        dados.update(sobrescritos)
        return dados

    def criar_estudante(self, numero, ativo=True, necessidade=Estudante.Necessidade.TEA):
        return Estudante.objects.create(
            matricula=f'20261{numero:09d}',
            nome=f'Estudante {numero:02d}',
            data_nascimento=date(2010, 5, 12),
            curso='Ensino Fundamental',
            necessidade=necessidade,
            ativo=ativo,
        )

    def test_usuario_fora_da_equipe_recebe_403(self):
        self.client.force_login(self.usuario_externo)

        response = self.client.get(reverse('aee:estudante_list'))

        self.assertEqual(response.status_code, 403)

    def test_visitante_e_encaminhado_para_login(self):
        self.client.logout()

        response = self.client.get(reverse('aee:estudante_list'))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, f'{reverse("login")}?next={reverse("aee:estudante_list")}')

    def test_tela_de_login_e_renderizada(self):
        response = self.client.get(reverse('login'))

        self.assertEqual(reverse('login'), '/login/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ACESSO INSTITUCIONAL')
        self.assertEqual(self.client.get('/accounts/login/').status_code, 404)

    def test_raiz_redireciona_para_login(self):
        response = self.client.get('/')

        self.assertRedirects(response, reverse('login'), fetch_redirect_response=False)

    def test_cadastra_e_edita_estudante(self):
        response = self.client.post(
            reverse('aee:estudante_create'),
            self.dados_validos(),
        )

        self.assertRedirects(response, reverse('aee:estudante_list'))
        estudante = Estudante.objects.get(matricula='20261014040018')
        dados_editados = self.dados_validos(
            matricula=estudante.matricula,
            nome='Nome Atualizado',
        )
        response = self.client.post(
            reverse('aee:estudante_update', args=[estudante.pk]),
            dados_editados,
        )

        self.assertRedirects(response, reverse('aee:estudante_list'))
        estudante.refresh_from_db()
        self.assertEqual(estudante.nome, 'Nome Atualizado')

    def test_lista_mostra_ativos_por_padrao_e_pagina_dez(self):
        for numero in range(1, 13):
            self.criar_estudante(numero)
        inativo = self.criar_estudante(13, ativo=False)

        response = self.client.get(reverse('aee:estudante_list'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['page_obj'].paginator.count, 12)
        self.assertEqual(len(response.context['estudantes']), 10)
        self.assertNotIn(inativo, response.context['estudantes'])

    def test_lista_busca_por_nome_ou_matricula_e_filtra_necessidade(self):
        estudante = self.criar_estudante(1, necessidade=Estudante.Necessidade.TEA)
        estudante.nome = 'Luna Busca'
        estudante.save(update_fields=['nome'])
        outro = self.criar_estudante(2, necessidade=Estudante.Necessidade.OUTRA)

        por_nome = self.client.get(reverse('aee:estudante_list'), {'q': 'Luna'})
        por_matricula = self.client.get(
            reverse('aee:estudante_list'),
            {'q': estudante.matricula},
        )
        por_necessidade = self.client.get(
            reverse('aee:estudante_list'),
            {'necessidade': Estudante.Necessidade.OUTRA},
        )

        self.assertEqual(list(por_nome.context['estudantes']), [estudante])
        self.assertEqual(list(por_matricula.context['estudantes']), [estudante])
        self.assertEqual(list(por_necessidade.context['estudantes']), [outro])

    def test_inativar_preserva_o_registro(self):
        estudante = self.criar_estudante(1)

        response = self.client.post(
            reverse('aee:estudante_inativar', args=[estudante.pk]),
        )

        self.assertRedirects(response, reverse('aee:estudante_list'))
        estudante.refresh_from_db()
        self.assertFalse(estudante.ativo)
        self.assertTrue(Estudante.objects.filter(pk=estudante.pk).exists())


class PEIWorkflowTests(TestCase):
    def setUp(self):
        User = get_user_model()
        equipe = Group.objects.create(name='equipe_aee')
        coordenacao = Group.objects.create(name='coordenacao_aee')
        self.equipe = User.objects.create_user(username='equipe', password='senha')
        self.equipe.groups.add(equipe)
        self.coordenador = User.objects.create_user(username='coordenador', password='senha')
        self.coordenador.groups.add(coordenacao)
        self.externo = User.objects.create_user(username='externo', password='senha')
        self.estudante = Estudante.objects.create(
            matricula='20261014040018',
            nome='Estudante PEI',
            data_nascimento=date(2010, 5, 12),
            curso='Ensino Fundamental',
            necessidade=Estudante.Necessidade.TEA,
        )
        self.client.force_login(self.equipe)

    def dados_pei(self, **sobrescritos):
        dados = {
            'estudante': self.estudante.pk,
            'periodo': '2026-1',
            'objetivos': 'Ampliar autonomia.',
            'adaptacoes': 'Usar apoio visual.',
        }
        dados.update(sobrescritos)
        return dados

    def criar_pei(self):
        response = self.client.post(reverse('aee:pei_create'), self.dados_pei())
        self.assertRedirects(response, reverse('aee:pei_list'))
        return PEI.objects.get()

    def transicionar(self, pei, usuario, situacao, justificativa=''):
        self.client.force_login(usuario)
        return self.client.post(
            reverse('aee:pei_transition', args=[pei.pk]),
            {'situacao': situacao, 'justificativa': justificativa},
        )

    def test_cria_rascunho_v1_e_rejeita_segundo_pei_do_periodo(self):
        pei = self.criar_pei()

        self.assertEqual(pei.situacao, PEI.Situacao.RASCUNHO)
        self.assertEqual(pei.versao, 1)
        response = self.client.post(reverse('aee:pei_create'), self.dados_pei())

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Já existe um PEI')
        self.assertEqual(PEI.objects.count(), 1)

    def test_transicao_invalida_perfil_errado_e_get_nao_alteram_situacao(self):
        pei = self.criar_pei()
        url = reverse('aee:pei_transition', args=[pei.pk])

        self.assertEqual(self.client.get(url).status_code, 405)
        self.transicionar(pei, self.coordenador, PEI.Situacao.EM_ANALISE)
        pei.refresh_from_db()
        self.assertEqual(pei.situacao, PEI.Situacao.RASCUNHO)

        self.transicionar(pei, self.equipe, PEI.Situacao.APROVADO)
        pei.refresh_from_db()
        self.assertEqual(pei.situacao, PEI.Situacao.RASCUNHO)
        self.assertFalse(pei.historico.exists())

    def test_devolucao_exige_justificativa_e_registra_todas_as_transicoes(self):
        pei = self.criar_pei()
        self.transicionar(pei, self.equipe, PEI.Situacao.EM_ANALISE)
        self.transicionar(pei, self.coordenador, PEI.Situacao.DEVOLVIDO)
        pei.refresh_from_db()

        self.assertEqual(pei.situacao, PEI.Situacao.EM_ANALISE)
        self.assertEqual(pei.historico.count(), 1)

        self.transicionar(
            pei,
            self.coordenador,
            PEI.Situacao.DEVOLVIDO,
            'Rever as adaptações propostas.',
        )
        pei.refresh_from_db()
        eventos = list(pei.historico.order_by('data_hora'))
        self.assertEqual(pei.situacao, PEI.Situacao.DEVOLVIDO)
        self.assertEqual(len(eventos), 2)
        self.assertEqual(eventos[0].situacao_anterior, PEI.Situacao.RASCUNHO)
        self.assertEqual(eventos[0].situacao_nova, PEI.Situacao.EM_ANALISE)
        self.assertEqual(eventos[0].usuario, self.equipe)
        self.assertIsNotNone(eventos[0].data_hora)
        self.assertEqual(eventos[1].situacao_anterior, PEI.Situacao.EM_ANALISE)
        self.assertEqual(eventos[1].situacao_nova, PEI.Situacao.DEVOLVIDO)
        self.assertEqual(eventos[1].usuario, self.coordenador)
        self.assertEqual(eventos[1].justificativa, 'Rever as adaptações propostas.')

    def test_aprovado_nao_edita_e_nova_versao_preserva_anterior(self):
        pei = self.criar_pei()
        self.transicionar(pei, self.equipe, PEI.Situacao.EM_ANALISE)
        self.transicionar(pei, self.coordenador, PEI.Situacao.APROVADO)
        pei.refresh_from_db()
        self.client.force_login(self.equipe)

        self.assertEqual(
            self.client.get(reverse('aee:pei_update', args=[pei.pk])).status_code,
            404,
        )
        pei.objetivos = 'Alteração indevida.'
        with self.assertRaises(ValidationError):
            pei.save()

        self.client.force_login(self.equipe)
        response = self.client.post(reverse('aee:pei_new_version', args=[pei.pk]))
        self.assertRedirects(response, reverse('aee:pei_list'))
        pei.refresh_from_db()
        nova_versao = PEI.objects.get(versao=2)
        self.assertEqual(pei.situacao, PEI.Situacao.APROVADO)
        self.assertEqual(pei.objetivos, 'Ampliar autonomia.')
        self.assertEqual(nova_versao.situacao, PEI.Situacao.RASCUNHO)
        self.assertEqual(nova_versao.autor, self.equipe)
        self.assertEqual(nova_versao.objetivos, pei.objetivos)
        self.assertEqual(nova_versao.adaptacoes, pei.adaptacoes)

    def test_usuario_externo_nao_acessa_fluxo_pei(self):
        self.client.force_login(self.externo)

        self.assertEqual(self.client.get(reverse('aee:pei_list')).status_code, 403)
        self.assertEqual(self.client.post(reverse('aee:pei_create'), self.dados_pei()).status_code, 403)


class PopularDadosCommandTests(TestCase):
    def test_popula_dados_em_banco_vazio_e_pode_ser_reexecutado(self):
        call_command('popular_dados', verbosity=0)
        call_command('popular_dados', verbosity=0)

        User = get_user_model()
        self.assertEqual(User.objects.count(), 4)
        self.assertEqual(Estudante.objects.count(), 5)
        self.assertEqual(Estudante.objects.filter(ativo=False).count(), 1)
        self.assertEqual(User.objects.get(username='prof1').estudantes_aee.count(), 1)
        self.assertTrue(all(
            len(matricula) == 14
            and matricula[:4].isdigit()
            and matricula[4] in {'1', '2'}
            and matricula[5:].isdigit()
            for matricula in Estudante.objects.values_list('matricula', flat=True)
        ))