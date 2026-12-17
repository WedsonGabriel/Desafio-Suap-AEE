from django.urls import path

from aee import views

app_name = 'aee'

urlpatterns = [
    path('', views.index, name='index'),
    path('estudantes/', views.EstudanteListView.as_view(), name='estudante_list'),
    path('estudantes/novo/', views.EstudanteCreateView.as_view(), name='estudante_create'),
    path(
        'estudantes/<int:pk>/editar/',
        views.EstudanteUpdateView.as_view(),
        name='estudante_update',
    ),
    path(
        'estudantes/<int:pk>/inativar/',
        views.EstudanteInativarView.as_view(),
        name='estudante_inativar',
    ),
    path('peis/', views.PEIListView.as_view(), name='pei_list'),
    path('peis/novo/', views.PEICreateView.as_view(), name='pei_create'),
    path('peis/<int:pk>/editar/', views.PEIUpdateView.as_view(), name='pei_update'),
    path(
        'peis/<int:pk>/transicionar/',
        views.PEITransitionView.as_view(),
        name='pei_transition',
    ),
    path(
        'peis/<int:pk>/nova-versao/',
        views.PEINovaVersaoView.as_view(),
        name='pei_new_version',
    ),
]