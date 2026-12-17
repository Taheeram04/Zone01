from django.db import migrations

BLOG_SLUG = "valencia-digital-summit-2026"
BLOG_TITLE = "Valencia Digital Summit (VDS+) 2026 - VALENCIA, SPAIN"

BLOG_SUMMARY = (
    "Our Head of Partnerships represented Lakehub / Zone01 Kisumu at the Valencia "
    "Digital Summit (VDS), connecting with startups, tech companies and enterprise "
    "leaders to explore opportunities for deploying Kenyan tech talent into the "
    "European market. 🌍"
)

BLOG_BODY = """<p>Our Head of Partnerships represented Lakehub / Zone01 Kisumu at the Valencia Digital Summit (VDS), one of Europe's biggest tech summits, connecting with startups, tech companies and enterprise leaders to explore opportunities for deploying Kenyan tech talent into the European market. 🌍</p>

<p>It was an exciting glimpse into Europe’s innovation ecosystem, with AI-driven solutions taking center stage across industries, from healthcare and real estate to defense and beyond.</p>

<p>One particularly interesting topic in our conversations was our ability to provide fully managed remote engineering teams based in Kenya, operating within European working hours and at a fraction of European hiring costs.</p>

<p>From full-stack and backend engineering to data analytics, AI applications, and DevOps, we have skilled, job-ready talent available for deployment.</p>

<p>We’re excited to turn these conversations into partnerships and connect more world-class Kenyan engineers with global opportunities.</p>

<p>🚀 Looking for engineering talent or an entire remote tech team? Let’s talk.</p>

<p>🔗 <a href="https://www.zone01kisumu.ke/hire">https://www.zone01kisumu.ke/hire</a></p>

<p>#Zone01Kisumu #ValenciaDigitalSummit #TechTalent #RemoteTeams #KenyanTech #VDS2026</p>"""


def seed_valencia_blog(apps, schema_editor):
    CommunityPost = apps.get_model("site_content", "CommunityPost")
    CommunityPost.objects.get_or_create(
        slug=BLOG_SLUG,
        defaults={
            "kind": "blog",
            "title": BLOG_TITLE,
            "summary": BLOG_SUMMARY,
            "body": BLOG_BODY,
            "category": "Stories",
            "author_name": "Zone01 Kisumu",
            "read_minutes": 3,
            "platform": "website",
            "is_published": True,
            "is_featured": True,
            "order": 0,
        },
    )


def unseed_valencia_blog(apps, schema_editor):
    CommunityPost = apps.get_model("site_content", "CommunityPost")
    CommunityPost.objects.filter(slug=BLOG_SLUG).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("site_content", "0029_seed_valencia_impact_story"),
    ]

    operations = [
        migrations.RunPython(seed_valencia_blog, unseed_valencia_blog),
    ]
