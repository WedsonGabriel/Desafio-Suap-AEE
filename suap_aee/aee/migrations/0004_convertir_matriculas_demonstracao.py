from django.db import migrations


MATRICULAS_ANTIGAS = (
    ('20260000000001', '20261014040018'),
    ('20260000000002', '20261014040019'),
    ('20260000000003', '20261014040020'),
    ('20260000000004', '20261014040021'),
    ('20260000000005', '20261014040022'),
    ('AEE2026001', '20261014040101'),
    ('AEE2026002', '20261014040102'),
    ('AEE2026003', '20261014040103'),
    ('AEE2026004', '20261014040104'),
    ('AEE2026005', '20261014040105'),
)


def converter_matriculas(apps, schema_editor):
    Estudante = apps.get_model('aee', 'Estudante')
    estudantes = Estudante.objects.using(schema_editor.connection.alias)

    for matricula_antiga, matricula_nova in MATRICULAS_ANTIGAS:
        estudantes.filter(matricula=matricula_antiga).update(matricula=matricula_nova)


def reverter_matriculas(apps, schema_editor):
    Estudante = apps.get_model('aee', 'Estudante')
    estudantes = Estudante.objects.using(schema_editor.connection.alias)

    for matricula_antiga, matricula_nova in MATRICULAS_ANTIGAS:
        estudantes.filter(matricula=matricula_nova).update(matricula=matricula_antiga)


class Migration(migrations.Migration):

    dependencies = [
        ('aee', '0003_alter_estudante_matricula'),
    ]

    operations = [
        migrations.RunPython(converter_matriculas, reverter_matriculas),
    ]