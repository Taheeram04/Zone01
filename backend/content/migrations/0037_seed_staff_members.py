from django.db import migrations

STAFF = [
    {
        "name": "Dorcas Owinoh",
        "role": "Co-Executive Director",
        "bio": "Co-leads Zone01 Kisumu and its mission to widen access to digital skills.",
        "order": 1,
    },
    {
        "name": "Caleb Nyoiro",
        "role": "Co-Executive Director",
        "bio": "Co-leads Zone01 Kisumu, focused on inclusive digital transformation and talent.",
        "order": 2,
    },
    {
        "name": "Torsten Kremser",
        "role": "Director Partnerships",
        "bio": "Connects Zone01 talent with employers and industry partners.",
        "order": 3,
    },
    {
        "name": "Paul Oguda",
        "role": "Head of Tech",
        "bio": "Leads the technical programme and hands-on learner projects.",
        "order": 4,
    },
    {
        "name": "Alpha Omondi",
        "role": "Tech Mentor (Bocal Team)",
        "bio": "Supports technical delivery and apprentice progress on campus.",
        "order": 5,
    },
    {
        "name": "Bellah Oyucho",
        "role": "Tech Mentor (Bocal Team)",
        "bio": "Supports technical delivery and apprentice progress on campus.",
        "order": 6,
    },
    {
        "name": "Rodgers Kaunda",
        "role": "Tech Mentor (Bocal Team)",
        "bio": "Supports technical delivery and apprentice progress on campus.",
        "order": 7,
    },
    {
        "name": "Deril Okoth",
        "role": "Communications Lead",
        "bio": "Leads communications and shares happenings from the Zone01 community.",
        "order": 8,
    },
    {
        "name": "Daisy Achieng",
        "role": "Communications Associate",
        "bio": "Supports communications and community details.",
        "order": 9,
    },
    {
        "name": "Lydiah Ojowi",
        "role": "Finance Manager",
        "bio": "Oversees finance and keeps campus programmes running.",
        "order": 10,
    },
    {
        "name": "Felix Odhiambo",
        "role": "Support Staff",
        "bio": "Supports daily campus operations and learner success at Zone01 Kisumu.",
        "order": 11,
    },
]


def seed_staff_members(apps, schema_editor):
    StaffMember = apps.get_model("site_content", "StaffMember")
    for member in STAFF:
        StaffMember.objects.get_or_create(
            name=member["name"],
            defaults={
                "role": member["role"],
                "bio": member["bio"],
                "order": member["order"],
            },
        )


def unseed_staff_members(apps, schema_editor):
    StaffMember = apps.get_model("site_content", "StaffMember")
    StaffMember.objects.filter(name__in=[member["name"] for member in STAFF]).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("site_content", "0036_impactupdate_author_name_and_published_at"),
    ]

    operations = [
        migrations.RunPython(seed_staff_members, unseed_staff_members),
    ]
