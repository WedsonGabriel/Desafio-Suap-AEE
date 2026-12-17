from django.contrib import admin

from aee.models import Acompanhamento, Estudante, HistoricoPEI, PEI


@admin.register(Estudante)
class EstudanteAdmin(admin.ModelAdmin):
    list_display = ('matricula', 'nome', 'curso', 'necessidade', 'ativo')
    list_filter = ('ativo', 'necessidade', 'curso')
    search_fields = ('matricula', 'nome', 'curso')


@admin.register(PEI)
class PEIAdmin(admin.ModelAdmin):
    list_display = ('estudante', 'periodo', 'situacao', 'versao', 'autor')
    list_filter = ('situacao', 'periodo')
    search_fields = ('estudante__matricula', 'estudante__nome', 'periodo')


@admin.register(HistoricoPEI)
class HistoricoPEIAdmin(admin.ModelAdmin):
    list_display = (
        'pei',
        'situacao_anterior',
        'situacao_nova',
        'usuario',
        'data_hora',
    )
    list_filter = ('situacao_anterior', 'situacao_nova', 'data_hora')
    search_fields = ('pei__estudante__matricula', 'pei__estudante__nome', 'usuario__username')


@admin.register(Acompanhamento)
class AcompanhamentoAdmin(admin.ModelAdmin):
    list_display = ('estudante', 'data', 'autor')
    list_filter = ('data',)
    search_fields = ('estudante__matricula', 'estudante__nome', 'autor__username')