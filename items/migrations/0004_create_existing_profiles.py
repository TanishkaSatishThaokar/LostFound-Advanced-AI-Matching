
from django.db import migrations


def create_profiles(apps, schema_editor):
    User = apps.get_model('auth', 'User')
    Profile = apps.get_model('items', 'Profile')

    for user in User.objects.all():
        Profile.objects.get_or_create(
            user_id=user.pk,
            defaults={'usn': ''}
        )


class Migration(migrations.Migration):

    dependencies = [
        ('items', '0003_alter_item_category_alter_item_date_event_and_more'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RunPython(
            create_profiles,
            migrations.RunPython.noop
        ),
    ]
