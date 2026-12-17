from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import OuterRef, Q, Subquery
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView, UpdateView

from aee.forms import EstudanteForm, PEIForm
from aee.models import Estudante, PEI


def index(request):
    return HttpResponse('Aplicação AEE')


class EquipeAEEMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.groups.filter(name='equipe_aee').exists()


class EquipeOuCoordenacaoMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.groups.filter(
            name__in=('equipe_aee', 'coordenacao_aee'),
        ).exists()


class EstudanteListView(EquipeAEEMixin, ListView):
    model = Estudante
    template_name = 'aee/estudante_lista.html'
    context_object_name = 'estudantes'
    paginate_by = 10

    def get_queryset(self):
        queryset = Estudante.objects.prefetch_related('docentes').order_by('nome', 'matricula')
        status = self.request.GET.get('status', 'ativos')
        if status == 'inativos':
            queryset = queryset.filter(ativo=False)
        elif status != 'todos':
            queryset = queryset.filter(ativo=True)

        termo = self.request.GET.get('q', '').strip()
        if termo:
            queryset = queryset.filter(
                Q(nome__icontains=termo) | Q(matricula__icontains=termo)
            )

        necessidade = self.request.GET.get('necessidade', '')
        if necessidade in Estudante.Necessidade.values:
            queryset = queryset.filter(necessidade=necessidade)

        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        parametros = self.request.GET.copy()
        parametros.pop('page', None)
        context['filtros_url'] = parametros.urlencode()
        context['q'] = self.request.GET.get('q', '').strip()
        context['status'] = self.request.GET.get('status', 'ativos')
        context['necessidade_selecionada'] = self.request.GET.get('necessidade', '')
        context['necessidades'] = Estudante.Necessidade.choices
        return context


class EstudanteCreateView(EquipeAEEMixin, CreateView):
    form_class = EstudanteForm
    template_name = 'aee/estudante_form.html'
    success_url = reverse_lazy('aee:estudante_list')
    extra_context = {'titulo': 'Cadastrar estudante'}


class EstudanteUpdateView(EquipeAEEMixin, UpdateView):
    model = Estudante
    form_class = EstudanteForm
    template_name = 'aee/estudante_form.html'
    success_url = reverse_lazy('aee:estudante_list')
    extra_context = {'titulo': 'Editar estudante'}


class EstudanteInativarView(EquipeAEEMixin, View):
    http_method_names = ['post']

    def post(self, request, pk):
        estudante = get_object_or_404(Estudante, pk=pk)
        if estudante.ativo:
            estudante.ativo = False
            estudante.save(update_fields=['ativo'])
            messages.success(request, f'{estudante.nome} foi inativado.')
        return redirect('aee:estudante_list')


class PEIListView(EquipeOuCoordenacaoMixin, ListView):
    model = PEI
    template_name = 'aee/pei_lista.html'
    context_object_name = 'peis'

    def get_queryset(self):
        ultima_versao = PEI.objects.filter(
            estudante_id=OuterRef('estudante_id'),
            periodo=OuterRef('periodo'),
        ).order_by('-versao').values('versao')[:1]
        return PEI.objects.annotate(
            ultima_versao=Subquery(ultima_versao),
        ).select_related('estudante', 'autor').prefetch_related(
            'historico__usuario',
        ).order_by('estudante__nome', 'periodo', '-versao')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['is_equipe_aee'] = self.request.user.groups.filter(
            name='equipe_aee',
        ).exists()
        context['is_coordenacao_aee'] = self.request.user.groups.filter(
            name='coordenacao_aee',
        ).exists()
        return context


class PEICreateView(EquipeAEEMixin, CreateView):
    model = PEI
    form_class = PEIForm
    template_name = 'aee/pei_form.html'
    success_url = reverse_lazy('aee:pei_list')
    extra_context = {'titulo': 'Novo PEI'}

    def form_valid(self, form):
        form.instance.autor = self.request.user
        return super().form_valid(form)


class PEIUpdateView(EquipeAEEMixin, UpdateView):
    model = PEI
    form_class = PEIForm
    template_name = 'aee/pei_form.html'
    success_url = reverse_lazy('aee:pei_list')
    extra_context = {'titulo': 'Editar PEI'}

    def get_queryset(self):
        return super().get_queryset().exclude(situacao=PEI.Situacao.APROVADO)


class PEITransitionView(EquipeOuCoordenacaoMixin, View):
    http_method_names = ['post']

    def post(self, request, pk):
        pei = get_object_or_404(PEI, pk=pk)
        try:
            pei.transicionar(
                request.POST.get('situacao', ''),
                request.user,
                request.POST.get('justificativa', ''),
            )
        except ValidationError as erro:
            messages.error(request, ' '.join(erro.messages))
        else:
            messages.success(request, 'Situação do PEI atualizada.')
        return redirect('aee:pei_list')


class PEINovaVersaoView(EquipeAEEMixin, View):
    http_method_names = ['post']

    def post(self, request, pk):
        with transaction.atomic():
            pei = get_object_or_404(PEI, pk=pk)
            Estudante.objects.select_for_update().get(pk=pei.estudante_id)
            pei = PEI.objects.select_for_update().get(pk=pk)
            ultima_versao = PEI.objects.filter(
                estudante=pei.estudante,
                periodo=pei.periodo,
            ).order_by('-versao').first()
            if pei.situacao != PEI.Situacao.APROVADO or ultima_versao.pk != pei.pk:
                messages.error(request, 'Só é possível criar versão a partir do PEI aprovado mais recente.')
            else:
                PEI.objects.create(
                    estudante=pei.estudante,
                    periodo=pei.periodo,
                    objetivos=pei.objetivos,
                    adaptacoes=pei.adaptacoes,
                    situacao=PEI.Situacao.RASCUNHO,
                    versao=pei.versao + 1,
                    autor=request.user,
                )
                messages.success(request, f'Rascunho da versão {pei.versao + 1} criado.')
        return redirect('aee:pei_list')