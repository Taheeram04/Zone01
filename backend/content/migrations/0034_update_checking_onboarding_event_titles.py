from django.db import migrations

EVENT_UPDATES = {
    "checking-january-2027": {
        "title": "Piscine 18 Check-in",
        "category": "Piscine 18",
    },
    "onboarding-january-2027": {
        "title": "Piscine 18 Onboarding",
        "category": "Piscine 18",
    },
}


def update_piscine_event_titles(apps, schema_editor):
    CommunityPost = apps.get_model("site_content", "CommunityPost")
    for slug, values in EVENT_UPDATES.items():
        CommunityPost.objects.filter(slug=slug).update(**values)


def restore_checking_onboarding_titles(apps, schema_editor):
    CommunityPost = apps.get_model("site_content", "CommunityPost")
    restore = {
        "checking-january-2027": {
            "title": "Checking",
            "category": "Onboarding",
        },
        "onboarding-january-2027": {
            "title": "Onboarding",
            "category": "Onboarding",
        },
    }
    for slug, values in restore.items():
        CommunityPost.objects.filter(slug=slug).update(**values)


class Migration(migrations.Migration):
    dependencies = [
        ("site_content", "0033_seed_chancen_mou_news"),
    ]

    operations = [
        migrations.RunPython(
            update_piscine_event_titles,
            restore_checking_onboarding_titles,
        ),
    ]
