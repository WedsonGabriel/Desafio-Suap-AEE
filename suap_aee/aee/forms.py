from django import forms

from aee.models import Estudante


class EstudanteForm(forms.ModelForm):
    class Meta:
        model = Estudante
        fields = (
            'matricula',
            'nome',
            'data_nascimento',
            'curso',
            'necessidade',
            'docentes',
        )
        widgets = {
            'matricula': forms.TextInput(attrs={'class': 'input', 'inputmode': 'numeric'}),
            'nome': forms.TextInput(attrs={'class': 'input'}),
            'data_nascimento': forms.DateInput(
                attrs={'class': 'input', 'type': 'date'},
                format='%Y-%m-%d',
            ),
            'curso': forms.TextInput(attrs={'class': 'input'}),
            'necessidade': forms.Select(attrs={'class': 'input'}),
            'docentes': forms.SelectMultiple(attrs={'class': 'input', 'size': 5}),
        }
        error_messages = {
            'matricula': {
                'unique': 'Já existe um estudante com esta matrícula.',
            },
        }