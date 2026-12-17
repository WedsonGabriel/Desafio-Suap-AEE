from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.db.models import Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, ListView, UpdateView

from aee.forms import EstudanteForm
from aee.models import Estudante


def index(request):
    return HttpResponse('Aplicação AEE')


class EquipeAEEMixin(LoginRequiredMixin, UserPassesTestMixin):
    def test_func(self):
        return self.request.user.groups.filter(name='equipe_aee').exists()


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