from django.db import migrations

STORY_TITLE = "Valencia Digital Summit (VDS+) 2026 - VALENCIA, SPAIN"

STORY_BODY = """Our Head of Partnerships represented Lakehub / Zone01 Kisumu at the Valencia Digital Summit (VDS), one of Europe's biggest tech summits, connecting with startups, tech companies and enterprise leaders to explore opportunities for deploying Kenyan tech talent into the European market. 🌍

It was an exciting glimpse into Europe’s innovation ecosystem, with AI-driven solutions taking center stage across industries, from healthcare and real estate to defense and beyond.

One particularly interesting topic in our conversations was our ability to provide fully managed remote engineering teams based in Kenya, operating within European working hours and at a fraction of European hiring costs.

From full-stack and backend engineering to data analytics, AI applications, and DevOps, we have skilled, job-ready talent available for deployment.

We’re excited to turn these conversations into partnerships and connect more world-class Kenyan engineers with global opportunities.

🚀 Looking for engineering talent or an entire remote tech team? Let’s talk.

🔗 https://www.zone01kisumu.ke/hire

#Zone01Kisumu #ValenciaDigitalSummit #TechTalent #RemoteTeams #KenyanTech #VDS2026"""


def seed_valencia_story(apps, schema_editor):
    ImpactUpdate = apps.get_model("site_content", "ImpactUpdate")
    ImpactUpdate.objects.get_or_create(
        title=STORY_TITLE,
        defaults={
            "information": STORY_BODY,
            "is_published": True,
            "order": 0,
        },
    )


def unseed_valencia_story(apps, schema_editor):
    ImpactUpdate = apps.get_model("site_content", "ImpactUpdate")
    ImpactUpdate.objects.filter(title=STORY_TITLE).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("site_content", "0028_seed_jobpost"),
    ]

    operations = [
        migrations.RunPython(seed_valencia_story, unseed_valencia_story),
    ]
