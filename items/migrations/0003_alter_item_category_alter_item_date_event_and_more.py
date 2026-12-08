
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


def update_existing_values(apps, schema_editor):
    Item = apps.get_model('items', 'Item')

    category_map = {
        'bag': 'Bag',
        'electronics': 'Electronics',
        'id card': 'ID card',
        'bottle': 'Bottle',
        'other': 'Other',
    }

    location_map = {
        'canteen': 'Canteen',
        'library': 'Library',
        'block a': 'Block A',
        'sports ground': 'Sports ground',
    }

    for old_value, new_value in category_map.items():
        Item.objects.filter(category=old_value).update(category=new_value)

    for old_value, new_value in location_map.items():
        Item.objects.filter(location=old_value).update(location=new_value)


class Migration(migrations.Migration):

    dependencies = [
        ('items', '0002_rename_date_field'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(
            update_existing_values,
            migrations.RunPython.noop
        ),
        migrations.AlterField(
            model_name='item',
            name='category',
            field=models.CharField(
                choices=[
                    ('Bag', 'Bag'),
                    ('Electronics', 'Electronics'),
                    ('ID card', 'ID card'),
                    ('Bottle', 'Bottle'),
                    ('Other', 'Other')
                ],
                max_length=20
            ),
        ),
        migrations.AlterField(
            model_name='item',
            name='date_event',
            field=models.DateField(verbose_name='Date'),
        ),
        migrations.AlterField(
            model_name='item',
            name='location',
            field=models.CharField(
                choices=[
                    ('Canteen', 'Canteen'),
                    ('Library', 'Library'),
                    ('Block A', 'Block A'),
                    ('Sports ground', 'Sports ground')
                ],
                max_length=30
            ),
        ),
        migrations.AlterField(
            model_name='item',
            name='status',
            field=models.CharField(
                choices=[('open', 'Open'), ('resolved', 'Resolved')],
                default='open',
                max_length=10
            ),
        ),
        migrations.AlterField(
            model_name='item',
            name='title',
            field=models.CharField(max_length=120),
        ),
        migrations.AlterField(
            model_name='item',
            name='verification_detail',
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.CreateModel(
            name='Profile',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True,
                    primary_key=True,
                    serialize=False,
                    verbose_name='ID'
                )),
                ('usn', models.CharField(max_length=20, verbose_name='USN')),
                ('user', models.OneToOneField(
                    on_delete=django.db.models.deletion.CASCADE,
                    to=settings.AUTH_USER_MODEL
                )),
            ],
        ),
    ]
