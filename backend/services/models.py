"""Service catalogue powering the public *Hire Talent* page.

Ported from the 01talentke_website ``services`` app. Each :class:`Service`
belongs to one category:

* ``what_we_offer`` — the service cards (Software Development, Staff
  Augmentation, ...).
* ``language`` / ``framework`` / ``specialization`` — the technologies the
  talent pool is proficient in.
* ``technical_expertise`` — kept for parity with the original app; not shown
  on the public page yet.
"""

import uuid

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils.text import slugify

# Icons are usually SVGs, but PNG/JPEG/WebP are accepted so editors can upload
# raster logos without converting them first.
ICON_EXTENSIONS = (".svg", ".png", ".jpg", ".jpeg", ".webp")
MAX_ICON_BYTES = 2 * 1024 * 1024

#: Markers that turn an uploaded SVG into a script-delivery vector. This is a
#: conservative blocklist for staff uploads; bitmap formats are preferred where
#: possible. It is applied to the whole file, not just the first bytes.
DANGEROUS_SVG_MARKERS = (
    "<script",
    "<foreignobject",
    "<iframe",
    "<embed",
    "<object",
    "javascript:",
    "data:text/html",
    "onload=",
    "onerror=",
    "onclick=",
    "onmouseover=",
    "onfocus=",
)


def validate_icon(file):
    """Accept SVG/bitmap icons and reject active content in SVGs."""
    name = (file.name or "").lower()
    if not name.endswith(ICON_EXTENSIONS):
        raise ValidationError("Upload an SVG, PNG, JPEG or WebP icon.")

    if file.size and file.size > MAX_ICON_BYTES:
        raise ValidationError("Icons must be 2 MB or smaller.")

    if name.endswith(".svg"):
        try:
            file.seek(0)
            content = file.read().decode("utf-8", errors="ignore")
            file.seek(0)
        except (OSError, UnicodeError) as exc:
            raise ValidationError("Invalid SVG file.") from exc

        lowered = content.lower()
        if "<svg" not in lowered:
            raise ValidationError("File is not a valid SVG.")
        if any(marker in lowered for marker in DANGEROUS_SVG_MARKERS):
            raise ValidationError(
                "This SVG contains active content. Upload a flattened or bitmap icon instead."
            )


class Service(models.Model):
    CATEGORY_CHOICES = [
        ("what_we_offer", "What We Offer"),
        ("technical_expertise", "Technical Expertise"),
        ("language", "Language"),
        ("framework", "Framework"),
        ("specialization", "Specialization"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255, default="Untitled")
    name = models.CharField(max_length=255)
    slug = models.SlugField(
        max_length=255,
        unique=True,
        blank=True,
        help_text="URL-friendly identifier. Generated from the name when left blank.",
    )
    description = models.TextField()
    category = models.CharField(
        max_length=50,
        choices=CATEGORY_CHOICES,
        default="what_we_offer",
        help_text="Category of the service",
    )
    image = models.FileField(
        upload_to="services/",
        null=True,
        blank=True,
        validators=[validate_icon],
        help_text="Icon shown next to the service (SVG preferred).",
    )
    order = models.PositiveIntegerField(
        default=0,
        help_text="Lower numbers are shown first within a category.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "services"
        ordering = ["category", "order", "name"]
        verbose_name = "service"
        verbose_name_plural = "services"

    def __str__(self):
        return self.title or self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = self._unique_slug()
        super().save(*args, **kwargs)

    def _unique_slug(self):
        base = slugify(self.name)[:240] or "service"
        slug = base
        suffix = 2
        clashes = Service.objects.exclude(pk=self.pk)
        while clashes.filter(slug=slug).exists():
            slug = f"{base}-{suffix}"
            suffix += 1
        return slug


class TalentRequest(models.Model):
    """An employer's request for a shortlist of Zone01 talent.

    This is the server-side record of the *Hire Talent* form. Keeping it in the
    database means a request survives even when the notification email cannot be
    delivered, and gives staff a place to follow up from the admin.
    """

    class Status(models.TextChoices):
        NEW = "new", "New"
        CONTACTED = "contacted", "Contacted"
        CLOSED = "closed", "Closed"

    EMPLOYMENT_CHOICES = [
        ("Full-time employment", "Full-time employment"),
        ("Fixed-term contract", "Fixed-term contract"),
        ("Paid internship", "Paid internship"),
        ("Freelance / project work", "Freelance / project work"),
    ]

    ARRANGEMENT_CHOICES = [
        ("Remote", "Remote"),
        ("Hybrid", "Hybrid"),
        ("Onsite in Kisumu", "Onsite in Kisumu"),
        ("Onsite elsewhere", "Onsite elsewhere"),
    ]

    name = models.CharField(max_length=200)
    organisation = models.CharField(max_length=200)
    email = models.EmailField(max_length=254)
    roles = models.CharField(max_length=300)
    skills = models.CharField(max_length=300)
    people = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(1000)],
        help_text="How many people the employer is looking for.",
    )
    employment = models.CharField(max_length=40, choices=EMPLOYMENT_CHOICES)
    arrangement = models.CharField(max_length=40, choices=ARRANGEMENT_CHOICES)
    start_date = models.DateField(
        null=True,
        blank=True,
        help_text="Approximate start date, when the employer has one.",
    )
    notes = models.TextField(
        max_length=600,
        blank=True,
        help_text="Timelines, seniority, team context or anything else.",
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.NEW)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "talent request"
        verbose_name_plural = "talent requests"

    def __str__(self):
        return f"{self.organisation} — {self.name}"
