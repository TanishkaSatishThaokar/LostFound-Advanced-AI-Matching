from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('items', '0004_create_existing_profiles')]

    operations = [
        migrations.AddField(model_name='item', name='appearance', field=models.TextField(blank=True, help_text='Shape, size, material, pattern, marks and other visible details.')),
        migrations.AddField(model_name='item', name='color', field=models.CharField(blank=True, max_length=60)),
        migrations.AddField(model_name='item', name='brand', field=models.CharField(blank=True, max_length=80)),
        migrations.AddField(model_name='item', name='distinctive_features', field=models.TextField(blank=True, help_text='Stickers, scratches, keychains, initials or other unique details.')),
    ]
