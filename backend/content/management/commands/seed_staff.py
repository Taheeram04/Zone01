"""Attach bundled staff photos to the seeded StaffMember rows.

Staff rows are created by migration ``0037_seed_staff_members``. This command
uploads each bundled WebP photo into configured media storage and links it to
the matching staff member. Safe to re-run: rows that already have a photo are
skipped.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from filer.models import Image

from content.models import StaffMember

ASSET_DIR = Path(__file__).resolve().parents[2] / "staff_assets"

STAFF_PHOTOS = {
    "Dorcas Owinoh": "01-dorcas.webp",
    "Caleb Nyoiro": "02-caleb.webp",
    "Torsten Kremser": "03-torsten.webp",
    "Paul Oguda": "04-paul.webp",
    "Alpha Omondi": "05-alpha.webp",
    "Bellah Oyucho": "06-bellah.webp",
    "Rodgers Kaunda": "07-rodgers.webp",
    "Deril Okoth": "08-deril.webp",
    "Daisy Achieng": "09-daisy.webp",
    "Lydiah Ojowi": "10-lydiah.webp",
    "Felix Odhiambo": "11-felix-odhiambo.webp",
}


class Command(BaseCommand):
    help = "Upload and attach the bundled photos to the staff rows."

    def handle(self, *args, **options):
        attached = 0
        for name, filename in STAFF_PHOTOS.items():
            member = StaffMember.objects.filter(name=name).first()
            if not member:
                self.stderr.write(f"Staff member not found: {name}")
                continue
            if member.photo_id:
                continue

            path = ASSET_DIR / filename
            if not path.exists():
                self.stderr.write(f"Missing image: {path}")
                continue

            data = path.read_bytes()
            image = Image.objects.create(
                file=ContentFile(data, name=filename),
                original_filename=filename,
                name=name,
                is_public=True,
                mime_type="image/webp",
                _file_size=len(data),
                sha1=hashlib.sha1(data).hexdigest(),
            )
            member.photo = image
            member.save(update_fields=["photo"])
            attached += 1

        self.stdout.write(self.style.SUCCESS(f"Attached {attached} staff photo(s)."))
