"""Attach the bundled Valencia Digital Summit image to its CMS rows.

The Impact story and blog post rows themselves are created by migrations
``0029_seed_valencia_impact_story`` and ``0030_seed_valencia_blog_post``. This
command uploads the bundled image into the configured media storage (local
media or S3/Tigris in production) and links it to both rows.

Safe to re-run: rows that already have an image are skipped.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from filer.models import Image

from content.models import CommunityPost, ImpactUpdate

STORY_TITLE = "Valencia Digital Summit (VDS+) 2026 - VALENCIA, SPAIN"
BLOG_SLUG = "valencia-digital-summit-2026"
NEWS_SLUG = "valencia-digital-summit-news-2026"
IMAGE_FILENAME = "valencia-digital-summit-2026.webp"
ASSET_DIR = Path(__file__).resolve().parents[2] / "impact_assets"


class Command(BaseCommand):
    help = "Attach the bundled image to the Valencia Digital Summit story and blog."

    def _make_image(self, data):
        return Image.objects.create(
            file=ContentFile(data, name=IMAGE_FILENAME),
            original_filename=IMAGE_FILENAME,
            name=STORY_TITLE,
            is_public=True,
            mime_type="image/webp",
            _file_size=len(data),
            sha1=hashlib.sha1(data).hexdigest(),
        )

    def handle(self, *args, **options):
        story = ImpactUpdate.objects.filter(title=STORY_TITLE).first()
        blog = CommunityPost.objects.filter(slug=BLOG_SLUG).first()
        news = CommunityPost.objects.filter(slug=NEWS_SLUG).first()

        if not story:
            self.stderr.write(f"Impact story row not found: {STORY_TITLE}")
        if not blog:
            self.stderr.write(f"Blog post row not found: {BLOG_SLUG}")
        if not news:
            self.stderr.write(f"News post row not found: {NEWS_SLUG}")

        if (
            story
            and story.image_id
            and (not blog or blog.cover_image_id)
            and (not news or news.cover_image_id)
        ):
            self.stdout.write("Valencia story, blog and news already have images; skipping.")
            return

        image = story.image if story and story.image_id else None
        path = ASSET_DIR / IMAGE_FILENAME

        if image is None:
            if not path.exists():
                self.stderr.write(f"Missing image: {path}")
                return
            data = path.read_bytes()
            image = self._make_image(data)

        attached = 0
        if story and not story.image_id:
            story.image = image
            story.save(update_fields=["image"])
            attached += 1

        if blog and not blog.cover_image_id:
            blog.cover_image = image
            blog.save(update_fields=["cover_image"])
            attached += 1

        if news and not news.cover_image_id:
            news.cover_image = image
            news.save(update_fields=["cover_image"])
            attached += 1

        if attached:
            self.stdout.write(
                self.style.SUCCESS(
                    "Attached Valencia Digital Summit image to story, blog and/or news."
                )
            )
        else:
            self.stdout.write("No images needed updating.")
