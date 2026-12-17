import datetime

import django.utils.timezone
from django.db import migrations, models


def set_valencia_story_metadata(apps, schema_editor):
    ImpactUpdate = apps.get_model("site_content", "ImpactUpdate")
    ImpactUpdate.objects.filter(
        title="Valencia Digital Summit (VDS+) 2026 - VALENCIA, SPAIN"
    ).update(
        author_name="Communication Team",
        published_at=datetime.date(2026, 10, 20),
    )


def clear_valencia_story_metadata(apps, schema_editor):
    ImpactUpdate = apps.get_model("site_content", "ImpactUpdate")
    ImpactUpdate.objects.filter(
        title="Valencia Digital Summit (VDS+) 2026 - VALENCIA, SPAIN"
    ).update(author_name="", published_at=django.utils.timezone.localdate())


class Migration(migrations.Migration):
    dependencies = [
        ("site_content", "0035_seed_valencia_news_post"),
    ]

    operations = [
        migrations.AddField(
            model_name="impactupdate",
            name="author_name",
            field=models.CharField(
                blank=True,
                help_text="Optional author or team shown on the impact story.",
                max_length=120,
            ),
        ),
        migrations.AddField(
            model_name="impactupdate",
            name="published_at",
            field=models.DateField(
                default=django.utils.timezone.localdate,
                help_text="Publication date shown with the impact story.",
            ),
        ),
        migrations.RunPython(
            set_valencia_story_metadata,
            clear_valencia_story_metadata,
        ),
    ]
