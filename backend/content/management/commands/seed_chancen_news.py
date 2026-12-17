"""Attach the bundled image to the Chancen International MoU news post.

The news post itself is created by migration ``0033_seed_chancen_mou_news``.
This command uploads the bundled image into configured media storage and links
it to the post's cover image.

Safe to re-run: rows that already have a cover image are skipped.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from filer.models import Image

from content.models import CommunityPost

NEWS_SLUG = "chancen-international-mou"
BLOG_SLUG = "chancen-international-mou-blog"
NEWS_TITLE = (
    "LakeHub and Chancen International sign MoU to extend financial support to "
    "Zone01 Kisumu Apprentices"
)
IMAGE_FILENAME = "chancen-mou-2026.webp"
ASSET_DIR = Path(__file__).resolve().parents[2] / "news_assets"


class Command(BaseCommand):
    help = "Attach the bundled image to the Chancen International MoU news post."

    def handle(self, *args, **options):
        news = CommunityPost.objects.filter(slug=NEWS_SLUG).first()
        blog = CommunityPost.objects.filter(slug=BLOG_SLUG).first()

        if not news:
            self.stderr.write(f"News post not found: {NEWS_SLUG}")
        if not blog:
            self.stderr.write(f"Blog post not found: {BLOG_SLUG}")

        if news and news.cover_image_id and (not blog or blog.cover_image_id):
            self.stdout.write("Chancen news and blog already have images; skipping.")
            return

        image = news.cover_image if news and news.cover_image_id else None
        if image is None:
            path = ASSET_DIR / IMAGE_FILENAME
            if not path.exists():
                self.stderr.write(f"Missing image: {path}")
                return
            data = path.read_bytes()
            image = Image.objects.create(
                file=ContentFile(data, name=IMAGE_FILENAME),
                original_filename=IMAGE_FILENAME,
                name=NEWS_TITLE,
                is_public=True,
                mime_type="image/webp",
                _file_size=len(data),
                sha1=hashlib.sha1(data).hexdigest(),
            )

        attached = 0
        if news and not news.cover_image_id:
            news.cover_image = image
            news.save(update_fields=["cover_image"])
            attached += 1
        if blog and not blog.cover_image_id:
            blog.cover_image = image
            blog.save(update_fields=["cover_image"])
            attached += 1

        if attached:
            self.stdout.write(self.style.SUCCESS("Attached Chancen International MoU image."))
        else:
            self.stdout.write("Chancen images already present.")
