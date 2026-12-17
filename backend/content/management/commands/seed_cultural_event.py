"""Attach the bundled image to the Cultural Week event row.

The event itself is created by migration ``0031_seed_cultural_week_event``.
This command uploads the bundled image into configured media storage and links
it to the event's cover image.

Safe to re-run: rows that already have a cover image are skipped.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from filer.models import Image

from content.models import CommunityPost

EVENT_SLUG = "cultural-week-2026"
EVENT_TITLE = "CULTURAL WEEK THAT ENDS ON December 17"
IMAGE_FILENAME = "cultural-week-2026.webp"
ASSET_DIR = Path(__file__).resolve().parents[2] / "event_assets"


class Command(BaseCommand):
    help = "Attach the bundled image to the Cultural Week event."

    def handle(self, *args, **options):
        event = CommunityPost.objects.filter(slug=EVENT_SLUG).first()
        if not event:
            self.stderr.write(f"Event row not found: {EVENT_SLUG}")
            return

        if event.cover_image_id:
            self.stdout.write("Cultural Week event already has an image; skipping.")
            return

        path = ASSET_DIR / IMAGE_FILENAME
        if not path.exists():
            self.stderr.write(f"Missing image: {path}")
            return

        data = path.read_bytes()
        image = Image.objects.create(
            file=ContentFile(data, name=IMAGE_FILENAME),
            original_filename=IMAGE_FILENAME,
            name=EVENT_TITLE,
            is_public=True,
            mime_type="image/webp",
            _file_size=len(data),
            sha1=hashlib.sha1(data).hexdigest(),
        )
        event.cover_image = image
        event.save(update_fields=["cover_image"])
        self.stdout.write(self.style.SUCCESS("Attached Cultural Week event image."))
