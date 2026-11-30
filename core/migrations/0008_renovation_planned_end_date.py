from datetime import timedelta

from django.db import migrations, models


def fill_planned_end_date(apps, schema_editor):
    # Existing rows need a value before the column can be NOT NULL. A finished renovation was
    # planned to end when it did; an unfinished one gets 30 days from its start as a placeholder.
    Renovation = apps.get_model('core', 'Renovation')
    for renovation in Renovation.objects.all():
        renovation.planned_end_date = (
            renovation.date_completed or renovation.date_started + timedelta(days=30)
        )
        renovation.save(update_fields=['planned_end_date'])


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0007_alter_agent_agent_id_alter_amenitytype_amenity_id_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='renovation',
            name='planned_end_date',
            field=models.DateField(db_column='Planned_End_Date', null=True),
        ),
        migrations.RunPython(fill_planned_end_date, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='renovation',
            name='planned_end_date',
            field=models.DateField(db_column='Planned_End_Date'),
        ),
        migrations.AddConstraint(
            model_name='renovation',
            constraint=models.CheckConstraint(
                condition=models.Q(planned_end_date__gte=models.F('date_started')),
                name='renovation_valid_planned_end',
            ),
        ),
    ]
