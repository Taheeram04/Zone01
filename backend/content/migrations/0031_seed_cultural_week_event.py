import datetime
from zoneinfo import ZoneInfo

from django.db import migrations

EVENT_SLUG = "cultural-week-2026"
EVENT_TITLE = "CULTURAL WEEK THAT ENDS ON December 17"
NAIROBI = ZoneInfo("Africa/Nairobi")


def seed_cultural_week_event(apps, schema_editor):
    CommunityPost = apps.get_model("site_content", "CommunityPost")
    CommunityPost.objects.get_or_create(
        slug=EVENT_SLUG,
        defaults={
            "kind": "event",
            "title": EVENT_TITLE,
            "summary": "",
            "category": "Cultural Week",
            "location": "Zone01 Kisumu Campus",
            "event_date": datetime.datetime(2026, 12, 17, 17, 0, tzinfo=NAIROBI),
            "platform": "website",
            "is_published": True,
            "is_featured": False,
            "order": 0,
        },
    )


def unseed_cultural_week_event(apps, schema_editor):
    CommunityPost = apps.get_model("site_content", "CommunityPost")
    CommunityPost.objects.filter(slug=EVENT_SLUG).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("site_content", "0030_seed_valencia_blog_post"),
    ]

    operations = [
        migrations.RunPython(seed_cultural_week_event, unseed_cultural_week_event),
    ]
