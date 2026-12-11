"""Create the editorial starter rows for the community hub.

The frontend ships with fallback cards so the design is never empty, but those
fallback cards are not editable in the CMS. This command promotes the starter
events, blog posts and podcast episodes into real ``CommunityPost`` rows so an
editor can change them from the admin.

Safe to re-run: a row is only created when its slug does not exist yet, so
edits made in the admin are never overwritten.
"""

from __future__ import annotations

import hashlib
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from filer.models import Image

from content.models import CommunityBlog, CommunityEvent, CommunityPodcast

ASSET_DIR = Path(__file__).resolve().parents[4] / "frontend" / "src" / "assets"
NAIROBI = ZoneInfo("Africa/Nairobi")

EVENTS = [
    {
        "slug": "campus-open-day-2026",
        "title": "Zone01 Campus Open Day & Tech Experience",
        "summary": "Tour the campus, meet the team and try a peer-learning session.",
        "category": "Open day",
        "location": "Zone01 Kisumu Campus",
        "event_date": datetime(2026, 12, 5, 10, 0, tzinfo=NAIROBI),
        "image": "US Embassy at Zone001.webp",
    },
    {
        "slug": "gdg-ai-training-2026",
        "title": "Google Developer Group AI Training",
        "summary": "A hands-on workshop on building with modern AI tools.",
        "category": "Workshop",
        "location": "Zone01 Kisumu Campus",
        "event_date": datetime(2026, 12, 12, 9, 0, tzinfo=NAIROBI),
        "image": "gdg.webp",
    },
    {
        "slug": "build-from-here-2026",
        "title": "Build From Here Conference & Cohort 1 Graduation",
        "summary": "Celebrating the first cohort and the projects they built.",
        "category": "Conference",
        "location": "Zone01 Kisumu Campus",
        "event_date": datetime(2026, 10, 16, 9, 0, tzinfo=NAIROBI),
        "image": "impact.webp",
    },
    {
        "slug": "community-hackathon-2027",
        "title": "Community Hackathon",
        "summary": "A day of building solutions for local challenges with mentors.",
        "category": "Hackathon",
        "location": "Zone01 Kisumu Campus",
        "event_date": datetime(2027, 1, 9, 9, 0, tzinfo=NAIROBI),
        "image": "flovian.webp",
    },
    {
        "slug": "guest-lecture-2027",
        "title": "Guest Lecture Series",
        "summary": "Industry practitioners share what they look for in new developers.",
        "category": "Guest lecture",
        "location": "Zone01 Kisumu Campus",
        "event_date": datetime(2027, 1, 16, 9, 0, tzinfo=NAIROBI),
        "image": "community-hero.webp",
    },
]

BLOGS = [
    {
        "slug": "women-in-tech",
        "title": "Women in Tech: Empowering the Next Generation of Developers",
        "summary": (
            "How Zone01 Kisumu is closing the digital divide and championing "
            "women in software engineering."
        ),
        "body": (
            "<p>Building a more inclusive tech ecosystem starts with opening "
            "the door to everyone. Meet the women building the next generation "
            "of software at Zone01 Kisumu.</p>"
        ),
        "category": "Community",
        "author_name": "Zone01 Kisumu",
        "read_minutes": 4,
        "image": "002.webp",
    },
    {
        "slug": "peer-learning-guide",
        "title": "Getting started with peer learning at Zone01",
        "summary": "What to expect from your first weeks of project-based, peer-led learning.",
        "body": (
            "<p>There are no lectures here. You learn by building, reviewing "
            "each other's work and asking better questions every day.</p>"
        ),
        "category": "Tutorial",
        "author_name": "Zone01 Kisumu",
        "read_minutes": 5,
        "image": "001.webp",
    },
    {
        "slug": "from-apprentice-to-hired",
        "title": "From apprentice to hired developer",
        "summary": "A learner's path from the first commit to a first paid role.",
        "body": (
            "<p>The journey from the piscine to a professional team is built "
            "on consistent practice, feedback and real projects.</p>"
        ),
        "category": "Career",
        "author_name": "Zone01 Kisumu",
        "read_minutes": 6,
        "image": "003.webp",
    },
]

PODCASTS = [
    {
        "slug": "accelerating-action",
        "title": "Accelerating Action",
        "summary": "Episode 2 · Hosted by Cynthia Oyango",
        "body": (
            "<p>Real conversations with the builders, mentors and partners "
            "behind Zone01 Kisumu — from first commit to first job.</p>"
        ),
        "category": "In The Zone Podcast",
        "author_name": "Cynthia Oyango",
        "external_url": "https://youtube.com/playlist?list=PLrqp13m-1b2HjFPL9IaASYv2MhbPgbC25",
        "image": "Podcast.webp",
        "is_featured": True,
    },
    {
        "slug": "episode-3-coming-soon",
        "title": "Episode 3: What Comes Next",
        "summary": "Episode 3 · Hosted by Zone01 Kisumu",
        "body": (
            "<p>The next conversation with the people building Western Kenya's tech ecosystem.</p>"
        ),
        "category": "In The Zone Podcast",
        "author_name": "Zone01 Kisumu",
        "external_url": "https://youtube.com/playlist?list=PLrqp13m-1b2HjFPL9IaASYv2MhbPgbC25",
        "image": None,
        "is_featured": False,
    },
]


class Command(BaseCommand):
    help = "Create editable CMS rows for the starter community content."

    def _attach_image(self, post, filename):
        if post.cover_image_id or not filename:
            return
        path = ASSET_DIR / filename
        if not path.exists():
            self.stderr.write(f"Asset not found, keeping fallback: {path}")
            return

        data = path.read_bytes()
        image = Image.objects.create(
            file=ContentFile(data, name=filename),
            original_filename=filename,
            name=f"{post.title} cover",
            is_public=True,
            _file_size=len(data),
            sha1=hashlib.sha1(data).hexdigest(),
        )
        post.cover_image = image
        post.save(update_fields=["cover_image"])

    def _seed(self, model, rows, extra=None):
        created = 0
        for row in rows:
            data = dict(row)
            image = data.pop("image", None)
            if extra:
                data.update(extra)
            post, is_new = model.objects.get_or_create(
                slug=data["slug"],
                defaults=data,
            )
            if not is_new:
                continue
            self._attach_image(post, image)
            created += 1
        return created

    def handle(self, *args, **options):
        events = self._seed(CommunityEvent, EVENTS)
        blogs = self._seed(CommunityBlog, BLOGS)
        podcasts = self._seed(CommunityPodcast, PODCASTS)

        self.stdout.write(
            self.style.SUCCESS(
                f"Created {events} event(s), {blogs} blog post(s) and "
                f"{podcasts} podcast episode(s)."
            )
        )
