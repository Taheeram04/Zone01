import datetime
from zoneinfo import ZoneInfo

from django.db import migrations

NAIROBI = ZoneInfo("Africa/Nairobi")

EVENTS = [
    {
        "slug": "checking-january-2027",
        "title": "Checking",
        "category": "Onboarding",
        "event_date": datetime.datetime(2027, 1, 7, 14, 0, tzinfo=NAIROBI),
        "order": 1,
    },
    {
        "slug": "onboarding-january-2027",
        "title": "Onboarding",
        "category": "Onboarding",
        "event_date": datetime.datetime(2027, 1, 8, 8, 30, tzinfo=NAIROBI),
        "order": 2,
    },
]


def seed_checking_and_onboarding_events(apps, schema_editor):
    CommunityPost = apps.get_model("site_content", "CommunityPost")
    for event in EVENTS:
        CommunityPost.objects.get_or_create(
            slug=event["slug"],
            defaults={
                "kind": "event",
                "title": event["title"],
                "summary": "",
                "category": event["category"],
                "location": "Zone01 Kisumu Campus",
                "event_date": event["event_date"],
                "platform": "website",
                "is_published": True,
                "is_featured": False,
                "order": event["order"],
            },
        )


def unseed_checking_and_onboarding_events(apps, schema_editor):
    CommunityPost = apps.get_model("site_content", "CommunityPost")
    CommunityPost.objects.filter(slug__in=[event["slug"] for event in EVENTS]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("site_content", "0031_seed_cultural_week_event"),
    ]

    operations = [
        migrations.RunPython(
            seed_checking_and_onboarding_events,
            unseed_checking_and_onboarding_events,
        ),
    ]
