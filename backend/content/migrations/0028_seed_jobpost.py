from django.db import migrations

JOB_SLUG = "business-development-talent-partnerships-lead"

JOB_DEFAULTS = {
    "eyebrow": "Career Opportunity",
    "headline": "We're Hiring!",
    "title": "Business Development & Talent Partnerships Lead",
    "location": "Nairobi, Kenya",
    "employment_type": "full_time",
    "summary": (
        "Are you excited by the idea of growing a young but ambitious tech business "
        "operation while building meaningful industry partnerships? Do you have a "
        "background in Human Resource Management? Do you pride yourself in identifying "
        "business opportunities, building relationships and closing a deal? Or do you "
        "think you understand talent acquisition, recruitment and the tech ecosystem?\n\n"
        "We are looking for you!"
    ),
    "about": (
        "Zone01 Kisumu is looking for a dynamic, commercially minded and highly "
        "networked professional to lead our business development, talent partnerships "
        "and developer relations function.\n\n"
        "As we expand our commercial operations, we are looking for someone who can "
        "connect our growing pool of technology talent to employers, secure technology "
        "projects, develop corporate partnerships and create new revenue opportunities.\n\n"
        "This is not a conventional HR role. It is an opportunity to combine people, "
        "business and technology to build a sustainable technology enterprise."
    ),
    "responsibilities": (
        "Build relationships with companies, HR leaders, CTOs and engineering managers.\n"
        "Identify and secure employment and paid project opportunities for our developers.\n"
        "Drive business development and acquiring clients for Zone01 Kisumu's technology services.\n"
        "Develop corporate partnerships and sponsored training opportunities.\n"
        "Support the commercialisation of our technology training products.\n"
        "Build relationships with developer communities and technology ecosystem partners.\n"
        "Organise industry engagements, developer meetups and employer networking opportunities.\n"
        "Manage the commercial pipeline and drive revenue generation."
    ),
    "requirements": (
        "A degree in HR, Business Administration, Business Information Technology, "
        "Marketing or a related field.\n"
        "3–5 years of relevant professional experience.\n"
        "Experience in business development, recruitment, talent acquisition, sales or "
        "corporate partnerships.\n"
        "Strong networking, communication, negotiation and relationship-management skills.\n"
        "An understanding of the technology industry and the needs of software developers.\n"
        "Someone who is proactive, commercially driven, resourceful and comfortable "
        "working towards targets.\n"
        "Fun at parties.\n"
        "Experience working with technology companies, startups, developer communities or "
        "digital skills programmes will be a significant advantage."
    ),
    "why_join": (
        "You will play a central role in building the bridge between African technology "
        "talent and the global technology market. Your work will directly contribute to "
        "creating employment opportunities for developers while helping Zone01 build a "
        "financially sustainable technology enterprise."
    ),
    "how_to_apply": (
        "Send your CV and a cover letter explaining why you are a good fit for this role "
        "to talent@zone01kisumu.ke with the subject line Business Development & Talent "
        "Partnerships Lead."
    ),
    "apply_email": "talent@zone01kisumu.ke",
    "subject_line": "Business Development & Talent Partnerships Lead",
    "application_deadline": "2027-01-06",
    "website_url": "https://zone01kisumu.ke",
    "info_email": "info@zone01kisumu.ke",
    "is_published": True,
    "order": 0,
}


def seed_jobpost(apps, schema_editor):
    JobPost = apps.get_model("site_content", "JobPost")
    JobPost.objects.get_or_create(slug=JOB_SLUG, defaults=JOB_DEFAULTS)


def unseed_jobpost(apps, schema_editor):
    JobPost = apps.get_model("site_content", "JobPost")
    JobPost.objects.filter(slug=JOB_SLUG).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("site_content", "0027_jobpost"),
    ]

    operations = [
        migrations.RunPython(seed_jobpost, unseed_jobpost),
    ]
