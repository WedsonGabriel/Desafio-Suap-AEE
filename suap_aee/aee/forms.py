from django import forms

from aee.models import Estudante, PEI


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


class PEIForm(forms.ModelForm):
    class Meta:
        model = PEI
        fields = ('estudante', 'periodo', 'objetivos', 'adaptacoes')
        widgets = {
            'estudante': forms.Select(attrs={'class': 'input'}),
            'periodo': forms.TextInput(attrs={'class': 'input', 'placeholder': '2026-1'}),
            'objetivos': forms.Textarea(attrs={'class': 'input', 'rows': 5}),
            'adaptacoes': forms.Textarea(attrs={'class': 'input', 'rows': 5}),
        }

    def clean(self):
        dados = super().clean()
        estudante = dados.get('estudante')
        periodo = dados.get('periodo')
        if estudante and periodo and PEI.objects.filter(
            estudante=estudante,
            periodo=periodo,
        ).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Já existe um PEI para este estudante e período.')
        return dados