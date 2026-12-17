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
]