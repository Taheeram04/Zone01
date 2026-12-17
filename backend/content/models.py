"""Site content that editors manage from the Django admin.

Two families of models live in this app:

**Block content** backs each block of the public website and is served to the
React frontend as JSON under ``/api/``:

* :class:`Partner`      - partner logos shown in the "Our partners" strip.
* :class:`StaffMember`  - team members and their roles.
* :class:`NewsUpdate`   - news posts (title, image, information).
* :class:`ImpactUpdate` - impact stories (title, image, information, report PDF).
* :class:`Report`      - downloadable PDF reports for the Impact page.
* :class:`Project`      - learner projects with a cover image, founders, cohort,
  details, tech stack and a link; :class:`ProjectImage` adds gallery pictures.
* :class:`CommunityPost` - a single stream of community updates tagged as news,
  events, blog or podcast, each optionally carrying an image, a video and a
  link to the social account it came from.
* :class:`PiscineDate` - the piscine schedule and notification in one list
  (each row carries its own date, banner message and active flag).
* :class:`Page` + :class:`PageSection` - editable content for a frontend page
  (home, about-us, community, ...), built from ordered reusable sections.

**Editorial stream** (SEO work) covers the time-stamped article/blog stream and
its taxonomy, which is what the public content pages are generated from:

* :class:`Category` - a taxonomy term used to group articles.
* :class:`Article`  - a news item, story or impact update with a workflow status.

Both sets are searchable from the Django admin through
:class:`core.search.TrigramSearchMixin`, backed by per-column GIN/trigram
indexes declared with :class:`core.indexes.GinTrigramIndex`.
"""

import datetime
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from djangocms_text.fields import HTMLField
from filer.fields.file import FilerFileField
from filer.fields.image import FilerImageField

from core.indexes import GinTrigramIndex

# Next-piscine alerts always start at 09:00 Kisumu time (EAT).
PISCINE_TIMEZONE = ZoneInfo("Africa/Nairobi")
PISCINE_START_TIME = datetime.time(9, 0)


def current_year():
    """Return the current year for date-based model defaults."""
    return timezone.now().year


#: Schemes safe to place in an ``href``. Values like ``javascript:`` or
#: ``data:`` would let an editor (or a compromised editor account) run script
#: when a visitor clicks a CMS-managed link.
SAFE_LINK_SCHEMES = {"http", "https", "mailto", "tel"}


def validate_safe_url(value):
    """Allow internal paths, fragment links and known-safe URL schemes only."""
    value = (value or "").strip()
    if not value:
        return
    if any(char in value for char in "\x00\r\n\t "):
        raise ValidationError("Links cannot contain whitespace or control characters.")
    if value.startswith("#"):
        return
    if value.startswith("/") and not value.startswith("//"):
        return

    parsed = urlparse(value)
    scheme = (parsed.scheme or "").lower()
    if scheme in {"http", "https"} and parsed.netloc:
        return
    if scheme in {"mailto", "tel"} and parsed.path:
        return
    raise ValidationError(
        "Use a path starting with / (e.g. /hire), a #fragment, or an http(s), mailto or tel URL."
    )


class OrderedContent(models.Model):
    """Shared behaviour for content that is listed in a fixed order."""

    order = models.PositiveIntegerField(
        default=0,
        help_text="Lower numbers appear first on the website.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True
        ordering = ["order", "id"]


class Partner(OrderedContent):
    """A partner organisation displayed with its logo."""

    name = models.CharField(max_length=150)
    logo = FilerImageField(
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="partner_logos",
        help_text="Square or wide logo, PNG/SVG preferred.",
    )
    information = models.TextField(blank=True, help_text="Short blurb about the partner.")

    class Meta(OrderedContent.Meta):
        verbose_name = "partner"
        verbose_name_plural = "partners"
        indexes = [
            GinTrigramIndex(fields=["name"], name="partner_name_trgm"),
        ]

    def __str__(self):
        return self.name


class StaffMember(OrderedContent):
    """A member of the Zone01 team."""

    name = models.CharField(max_length=150)
    role = models.CharField(max_length=150, help_text="e.g. Lead Instructor")
    photo = FilerImageField(
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="staff_photos",
        help_text="Portrait photo of the staff member.",
    )
    bio = models.TextField(blank=True, help_text="Short biography.")

    class Meta(OrderedContent.Meta):
        verbose_name = "staff member"
        verbose_name_plural = "staff"
        indexes = [
            GinTrigramIndex(fields=["name"], name="staff_name_trgm"),
            GinTrigramIndex(fields=["role"], name="staff_role_trgm"),
        ]

    def __str__(self):
        return f"{self.name} - {self.role}"


class NewsUpdate(OrderedContent):
    """A news post shown on the website."""

    title = models.CharField(max_length=200)
    image = FilerImageField(
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="news_images",
    )
    information = HTMLField(
        blank=True,
        configuration="COMMUNITY_POST_EDITOR",
        help_text=(
            "The news story. Use the toolbar for fonts, font sizes, "
            "bold/italic/underline, colours, lists, links and more."
        ),
    )
    is_published = models.BooleanField(default=True, help_text="Uncheck to hide from the website.")
    is_featured = models.BooleanField(
        default=False,
        help_text="Include this news item in the featured banner rotation.",
    )
    published_at = models.DateTimeField(default=timezone.now)

    class Meta(OrderedContent.Meta):
        verbose_name = "news update"
        verbose_name_plural = "news"
        ordering = ["-is_featured", "-published_at", "order", "id"]
        indexes = [
            GinTrigramIndex(fields=["title"], name="news_title_trgm"),
        ]

    def __str__(self):
        return self.title


class NewsPhoto(OrderedContent):
    """A picture in a news story's gallery (up to 10 per story)."""

    news = models.ForeignKey(
        NewsUpdate,
        on_delete=models.CASCADE,
        related_name="photos",
    )
    image = FilerImageField(
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="news_photo_images",
    )
    caption = models.CharField(
        max_length=200,
        blank=True,
        help_text="Optional caption shown with the picture.",
    )

    class Meta(OrderedContent.Meta):
        verbose_name = "news photo"
        verbose_name_plural = "news photos"

    def __str__(self):
        return self.caption or f"Photo for {self.news.title}"


class ImpactUpdate(OrderedContent):
    """An impact story shown on the website."""

    title = models.CharField(max_length=200)
    author_name = models.CharField(
        max_length=120,
        blank=True,
        help_text="Optional author or team shown on the impact story.",
    )
    published_at = models.DateField(
        default=timezone.localdate,
        help_text="Publication date shown with the impact story.",
    )
    image = FilerImageField(
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="impact_images",
    )
    report = FilerFileField(
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="impact_reports",
        help_text="Optional PDF report visitors can download from this impact story.",
    )
    information = models.TextField(blank=True, help_text="The impact story.")
    is_published = models.BooleanField(default=True, help_text="Uncheck to hide from the website.")

    class Meta(OrderedContent.Meta):
        verbose_name = "impact update"
        verbose_name_plural = "impact"
        ordering = ["order", "id"]
        indexes = [
            GinTrigramIndex(fields=["title"], name="impact_title_trgm"),
        ]

    def __str__(self):
        return self.title


class Report(OrderedContent):
    """A downloadable PDF report shown on the Impact page."""

    title = models.CharField(
        max_length=200,
        help_text='Report name shown on the website, e.g. "2025 Annual Report".',
    )
    year = models.PositiveIntegerField(
        default=current_year,
        help_text="Report year, used to group reports on the website.",
    )
    cover = FilerImageField(
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="report_covers",
        help_text="Cover image shown on the report card.",
    )
    report = FilerFileField(
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="published_reports",
        help_text="Upload the PDF. Leave empty to show a placeholder card.",
    )
    published_at = models.DateField(
        default=timezone.localdate,
        help_text="Publication date used for ordering and display.",
    )
    is_published = models.BooleanField(
        default=True,
        help_text="Uncheck to hide this report from the website.",
    )

    class Meta(OrderedContent.Meta):
        verbose_name = "report"
        verbose_name_plural = "reports"
        ordering = ["order", "-published_at", "id"]
        indexes = [
            GinTrigramIndex(fields=["title"], name="report_title_trgm"),
        ]

    def __str__(self):
        return self.title


class JobPost(OrderedContent):
    """A job opportunity shown in the Careers page "Job Applications" section.

    Editors create, edit and delete vacancies from the Django admin. Only
    published rows are exposed by the public API, so unpublishing or deleting
    a post removes it from the website immediately.
    """

    class EmploymentType(models.TextChoices):
        FULL_TIME = "full_time", "Full-time"
        PART_TIME = "part_time", "Part-time"
        CONTRACT = "contract", "Contract"
        INTERNSHIP = "internship", "Internship"

    eyebrow = models.CharField(
        max_length=80,
        blank=True,
        default="Career Opportunity",
        help_text='Small label above the headline, e.g. "Career Opportunity".',
    )
    headline = models.CharField(
        max_length=120,
        blank=True,
        default="We're Hiring!",
        help_text='Short callout above the job title, e.g. "We\'re Hiring!".',
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(
        max_length=200,
        unique=True,
        help_text="URL-safe identifier, generated from the title.",
    )
    location = models.CharField(
        max_length=150,
        blank=True,
        help_text="Job location, e.g. Nairobi, Kenya.",
    )
    employment_type = models.CharField(
        max_length=30,
        choices=EmploymentType.choices,
        blank=True,
        default=EmploymentType.FULL_TIME,
    )
    summary = models.TextField(
        blank=True,
        help_text="Intro shown under the title. Leave a blank line between paragraphs.",
    )
    about = models.TextField(
        blank=True,
        help_text="About the role. Leave a blank line between paragraphs.",
    )
    responsibilities = models.TextField(
        blank=True,
        help_text="One responsibility per line; each line becomes a bullet.",
    )
    requirements = models.TextField(
        blank=True,
        help_text="One requirement per line; each line becomes a bullet.",
    )
    why_join = models.TextField(
        blank=True,
        help_text="Why join Zone01. Leave a blank line between paragraphs.",
    )
    how_to_apply = models.TextField(
        blank=True,
        help_text="How to apply. Leave a blank line between paragraphs.",
    )
    apply_email = models.EmailField(
        blank=True,
        default="talent@zone01kisumu.ke",
        help_text="Where applications are sent.",
    )
    subject_line = models.CharField(
        max_length=200,
        blank=True,
        help_text="Email subject line for applications. Defaults to the job title.",
    )
    application_deadline = models.DateField(
        null=True,
        blank=True,
        help_text="Optional application deadline shown on the card.",
    )
    website_url = models.URLField(
        blank=True,
        default="https://zone01kisumu.ke",
    )
    info_email = models.EmailField(
        blank=True,
        default="info@zone01kisumu.ke",
    )
    is_published = models.BooleanField(
        default=True,
        help_text="Uncheck to hide this job from the Careers page.",
    )
    published_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta(OrderedContent.Meta):
        verbose_name = "job post"
        verbose_name_plural = "job posts"
        ordering = ["order", "-published_at", "id"]
        indexes = [
            GinTrigramIndex(fields=["title"], name="jobpost_title_trgm"),
            GinTrigramIndex(fields=["location"], name="jobpost_location_trgm"),
        ]

    def __str__(self):
        return self.title

    @property
    def email_subject(self):
        return self.subject_line or self.title


class Project(OrderedContent):
    """A learner project shown on the website.

    Editors manage projects in the admin: cover image, name, founders, cohort,
    a description of what the project does, the tech used and a link to the
    live site. Extra pictures can be added through :class:`ProjectImage`.
    """

    name = models.CharField(max_length=200)
    slug = models.SlugField(
        max_length=200,
        unique=True,
        help_text="URL-safe identifier, generated from the name.",
    )
    founders = models.CharField(
        max_length=300,
        blank=True,
        help_text="Comma-separated names of the founders/learners who built it.",
    )
    cohort = models.CharField(
        max_length=100,
        blank=True,
        help_text="Cohort that built the project, e.g. Cohort 3 (2025).",
    )
    description = models.TextField(
        blank=True,
        help_text="Project details: what it does and the problem it solves.",
    )
    tech = models.CharField(
        max_length=300,
        blank=True,
        help_text="Comma-separated technologies used, e.g. Django, React, PostgreSQL.",
    )
    website_url = models.URLField(
        blank=True,
        help_text="Optional public link to the live project.",
    )
    image = FilerImageField(
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="project_covers",
        help_text="Cover picture shown on the project card.",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Uncheck to hide this project from the website.",
    )

    class Meta(OrderedContent.Meta):
        verbose_name = "project"
        verbose_name_plural = "projects"
        indexes = [
            GinTrigramIndex(fields=["name"], name="project_name_trgm"),
            GinTrigramIndex(fields=["founders"], name="project_founders_trgm"),
            GinTrigramIndex(fields=["cohort"], name="project_cohort_trgm"),
            GinTrigramIndex(fields=["tech"], name="project_tech_trgm"),
            GinTrigramIndex(fields=["description"], name="project_description_trgm"),
        ]

    def __str__(self):
        return self.name


class ProjectImage(OrderedContent):
    """An extra picture in a project's gallery."""

    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name="gallery",
    )
    image = FilerImageField(
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="project_gallery_images",
    )
    caption = models.CharField(
        max_length=200,
        blank=True,
        help_text="Optional caption shown with the picture.",
    )

    class Meta(OrderedContent.Meta):
        verbose_name = "project image"
        verbose_name_plural = "project images"

    def __str__(self):
        return self.caption or f"Image for {self.project.name}"


class CommunityPost(OrderedContent):
    """An item in the community hub, grouped by :attr:`kind`.

    One model backs all four groups on the public "Community" page (news,
    events, blog and podcast) so editors manage everything from a single admin
    list. A post can carry a picture (:attr:`cover_image`), a video
    (:attr:`video_url`) and/or a link to the social post it came from
    (:attr:`external_url` + :attr:`platform`); the frontend renders whichever
    of these are set.
    """

    class Kind(models.TextChoices):
        NEWS = "news", "News"
        EVENT = "event", "Event"
        BLOG = "blog", "Blog"
        PODCAST = "podcast", "Podcast"

    class Platform(models.TextChoices):
        WEBSITE = "website", "Website"
        FACEBOOK = "facebook", "Facebook"
        X = "x", "X (Twitter)"
        INSTAGRAM = "instagram", "Instagram"
        LINKEDIN = "linkedin", "LinkedIn"
        YOUTUBE = "youtube", "YouTube"
        TIKTOK = "tiktok", "TikTok"

    kind = models.CharField(
        max_length=20,
        choices=Kind.choices,
        default=Kind.NEWS,
        help_text="Which community group this post belongs to.",
    )
    title = models.CharField(max_length=200)
    slug = models.SlugField(
        max_length=200,
        unique=True,
        help_text="URL-safe identifier, generated from the title.",
    )
    summary = models.CharField(
        max_length=300,
        blank=True,
        help_text="One-line teaser shown on the collapsed row and cards.",
    )
    category = models.CharField(
        max_length=80,
        blank=True,
        help_text=(
            "Optional card label: news category, event type, blog category, or podcast series."
        ),
    )
    author_name = models.CharField(
        max_length=120,
        blank=True,
        help_text="Optional author or host name shown on blog and podcast cards.",
    )
    read_minutes = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Optional reading time for blog cards, in minutes.",
    )
    location = models.CharField(
        max_length=200,
        blank=True,
        help_text="Optional venue or address shown on event cards.",
    )
    body = HTMLField(
        blank=True,
        configuration="COMMUNITY_POST_EDITOR",
        help_text=(
            "The full story or episode notes. Use the toolbar for fonts, font "
            "sizes, bold/italic/underline, colours, lists, links and more."
        ),
    )
    cover_image = FilerImageField(
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="community_post_covers",
        help_text="Picture shown on the card (poster frame for a video).",
    )
    video_url = models.URLField(
        blank=True,
        help_text="Optional video/episode URL, e.g. a YouTube or podcast link.",
    )
    external_url = models.URLField(
        blank=True,
        help_text="Optional link to the original post on a social platform.",
    )
    platform = models.CharField(
        max_length=20,
        choices=Platform.choices,
        default=Platform.WEBSITE,
        help_text="Where this post came from (drives the badge on the card).",
    )
    event_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="For events: when it takes place.",
    )
    published_at = models.DateTimeField(default=timezone.now)
    is_published = models.BooleanField(default=True, help_text="Uncheck to hide from the website.")
    is_featured = models.BooleanField(
        default=False,
        help_text="Pin to the front of its group on the website.",
    )
    updated_at = models.DateTimeField(auto_now=True)

    class Meta(OrderedContent.Meta):
        verbose_name = "community post"
        verbose_name_plural = "community posts"
        ordering = ["-is_featured", "-published_at", "order", "id"]
        indexes = [
            models.Index(fields=["kind", "is_published"], name="community_kind_pub_idx"),
            # One GIN/trigram index per column searched in the admin: see
            # core.indexes.GinTrigramIndex for why these are single-column.
            GinTrigramIndex(fields=["title"], name="community_title_trgm"),
            GinTrigramIndex(fields=["summary"], name="community_summary_trgm"),
            GinTrigramIndex(fields=["body"], name="community_body_trgm"),
            GinTrigramIndex(fields=["slug"], name="community_slug_trgm"),
        ]

    def __str__(self):
        return f"{self.get_kind_display()}: {self.title}"


class _KindManager(models.Manager):
    kind = None

    def get_queryset(self):
        return super().get_queryset().filter(kind=self.kind)


class CommunityEventManager(_KindManager):
    kind = CommunityPost.Kind.EVENT


class CommunityBlogManager(_KindManager):
    kind = CommunityPost.Kind.BLOG


class CommunityPodcastManager(_KindManager):
    kind = CommunityPost.Kind.PODCAST


class CommunityEvent(CommunityPost):
    """Admin proxy so events get their own menu entry and filtered list."""

    objects = CommunityEventManager()

    class Meta:
        proxy = True
        verbose_name = "event"
        verbose_name_plural = "events"

    def save(self, *args, **kwargs):
        self.kind = CommunityPost.Kind.EVENT
        super().save(*args, **kwargs)


class CommunityBlog(CommunityPost):
    """Admin proxy so blog posts get their own menu entry and filtered list."""

    objects = CommunityBlogManager()

    class Meta:
        proxy = True
        verbose_name = "blog post"
        verbose_name_plural = "blog posts"

    def save(self, *args, **kwargs):
        self.kind = CommunityPost.Kind.BLOG
        super().save(*args, **kwargs)


class CommunityPodcast(CommunityPost):
    """Admin proxy so podcast episodes get their own menu entry and list."""

    objects = CommunityPodcastManager()

    class Meta:
        proxy = True
        verbose_name = "podcast episode"
        verbose_name_plural = "podcast episodes"

    def save(self, *args, **kwargs):
        self.kind = CommunityPost.Kind.PODCAST
        super().save(*args, **kwargs)


class CommunityPostPhoto(OrderedContent):
    """A gallery picture for a community post (up to 10 per post)."""

    post = models.ForeignKey(
        CommunityPost,
        on_delete=models.CASCADE,
        related_name="photos",
    )
    image = FilerImageField(
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="community_post_photo_images",
    )
    caption = models.CharField(
        max_length=200,
        blank=True,
        help_text="Optional caption shown with the picture.",
    )

    class Meta(OrderedContent.Meta):
        verbose_name = "community post photo"
        verbose_name_plural = "community post photos"

    def __str__(self):
        return self.caption or f"Photo for {self.post.title}"


class CommunityStream(models.Model):
    """Visibility switch for one stream of the Community Hub.

    News, events, blog and podcast are always queried from
    :class:`CommunityPost`; this model only decides whether the matching row is
    shown on the public Community page. Editors can turn a stream on when its
    first post is ready, and off again without deleting the posts.
    """

    kind = models.CharField(
        max_length=20,
        choices=CommunityPost.Kind.choices,
        unique=True,
        help_text="Which community group this switch controls.",
    )
    label = models.CharField(
        max_length=60,
        blank=True,
        help_text="Optional label shown on the website. Defaults to the kind.",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Show this stream on the Community Hub when it has posts.",
    )
    order = models.PositiveIntegerField(
        default=0,
        help_text="Lower numbers are shown first.",
    )

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "community stream"
        verbose_name_plural = "community streams"

    def __str__(self):
        return self.label or self.get_kind_display()


class SiteLink(OrderedContent):
    """A navigation link rendered in the website header.

    Editors add, reorder and hide header links from the admin. :attr:`url` may
    be an internal path (``/about``) or a full external URL (``https://...``).
    """

    label = models.CharField(max_length=100)
    url = models.CharField(
        max_length=500,
        validators=[validate_safe_url],
        help_text="Internal path (e.g. /about) or a full external URL (https://...).",
    )
    is_active = models.BooleanField(default=True, help_text="Uncheck to hide from the website.")
    open_in_new_tab = models.BooleanField(
        default=False,
        help_text="Open this link in a new tab.",
    )
    show_chevron = models.BooleanField(
        default=False,
        help_text="Show a small dropdown chevron next to the label.",
    )

    class Meta(OrderedContent.Meta):
        verbose_name = "site link"
        verbose_name_plural = "site links"

    def __str__(self):
        return self.label

    @property
    def is_external(self):
        """True when the link points off-site, so the frontend can use an ``<a>``."""
        return self.url.startswith(("http://", "https://", "//"))


class PiscineDate(models.Model):
    """One scheduled piscine, with its notification settings.

    Every row is a piscine: the date it starts (09:00 Kisumu time, EAT), an
    optional label, and the banner text for that piscine. The website always
    targets the soonest upcoming active row, so the countdown rolls on to the
    next date automatically once a piscine begins -- no manual re-activation
    needed.

    There is no separate settings row: the notification is simply the next
    active entry in this list. Deactivating the remaining upcoming rows turns
    the banner off.
    """

    date = models.DateField(
        help_text="Date this piscine starts (09:00 EAT).",
    )
    label = models.CharField(
        max_length=120,
        blank=True,
        help_text="Optional label for this date. Leave blank for the default.",
    )
    message = models.CharField(
        max_length=255,
        blank=True,
        help_text=(
            "Optional banner text for this piscine. The soonest upcoming "
            "date's message is shown on the website."
        ),
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Uncheck to hide this piscine from the website.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True, null=True)

    class Meta:
        ordering = ["date", "id"]
        verbose_name = "piscine date"
        verbose_name_plural = "piscine dates"

    def __str__(self):
        if self.label:
            return f"{self.date:%d %b %Y} - {self.label}"
        return f"{self.date:%d %b %Y}"

    @property
    def starts_at(self):
        """Timezone-aware start moment (09:00 EAT on :attr:`date`)."""
        naive = datetime.datetime.combine(self.date, PISCINE_START_TIME)
        return timezone.make_aware(naive, PISCINE_TIMEZONE)

    @property
    def is_upcoming(self):
        """True while this date's 09:00 EAT start is still ahead."""
        return self.starts_at > timezone.now()

    @classmethod
    def upcoming(cls):
        """Active dates whose start is still ahead, soonest first."""
        now = timezone.now()
        return [obj for obj in cls.objects.filter(is_active=True) if obj.starts_at > now]

    @classmethod
    def next_upcoming(cls):
        """The soonest upcoming active date, or ``None`` when there are none."""
        return next(iter(cls.upcoming()), None)


class Category(models.Model):
    """A taxonomy term for grouping articles."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"
        # One GIN/trigram index per column searched in the admin: see
        # core.indexes.GinTrigramIndex for why these are single-column.
        indexes = [
            GinTrigramIndex(fields=["name"], name="category_name_trgm"),
            GinTrigramIndex(fields=["slug"], name="category_slug_trgm"),
            GinTrigramIndex(fields=["description"], name="category_description_trgm"),
        ]

    def __str__(self):
        return self.name


class Article(models.Model):
    """A news item, story, or impact update."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        IN_REVIEW = "in_review", "In review"
        PUBLISHED = "published", "Published"
        ARCHIVED = "archived", "Archived"

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    category = models.ForeignKey(
        Category,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="articles",
    )
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="articles",
    )
    summary = models.CharField(max_length=300, blank=True)
    body = models.TextField(blank=True)
    cover_image = FilerImageField(
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="article_covers",
    )
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-published_at", "-created_at"]
        indexes = [
            # Named explicitly: the changelist filters on this pair, and a
            # generated name would change if the field list is ever reordered.
            models.Index(fields=["status", "published_at"], name="article_status_published_idx"),
            # One GIN/trigram index per column searched in the admin: see
            # core.indexes.GinTrigramIndex for why these are single-column.
            GinTrigramIndex(fields=["title"], name="article_title_trgm"),
            GinTrigramIndex(fields=["summary"], name="article_summary_trgm"),
            GinTrigramIndex(fields=["body"], name="article_body_trgm"),
            GinTrigramIndex(fields=["slug"], name="article_slug_trgm"),
        ]

    def __str__(self):
        return self.title


class Page(OrderedContent):
    """Editable content for one frontend page.

    A page is identified by its ``slug`` (the URL segment, e.g. ``about-us``)
    and is built from any number of ordered :class:`PageSection` rows. Editors
    create the page in the admin and add sections as needed, so the same
    structure works for every page of the site.
    """

    slug = models.SlugField(
        max_length=100,
        unique=True,
        help_text="URL segment, e.g. about-us. Use 'home' for the landing page.",
    )
    title = models.CharField(max_length=200, help_text="Page name shown in the nav/header.")
    subtitle = models.CharField(
        max_length=255,
        blank=True,
        help_text="Optional hero subtitle under the title.",
    )
    hero_image = FilerImageField(
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="page_hero_images",
        help_text="Optional hero/banner image for the page.",
    )
    meta_title = models.CharField(
        max_length=200,
        blank=True,
        help_text="Optional SEO title. Falls back to the page title.",
    )
    meta_description = models.CharField(
        max_length=300,
        blank=True,
        help_text="Optional SEO description.",
    )
    is_published = models.BooleanField(default=True, help_text="Uncheck to hide from the website.")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta(OrderedContent.Meta):
        verbose_name = "page"
        verbose_name_plural = "pages"
        ordering = ["order", "id"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        if self.slug == "home":
            return "/"
        return f"/{self.slug}"


class PageSection(models.Model):
    """One ordered block of content inside a :class:`Page`.

    Sections are intentionally generic (heading, copy, image and an optional
    call to action) so editors can compose any page without code changes.
    """

    page = models.ForeignKey(
        Page,
        on_delete=models.CASCADE,
        related_name="sections",
    )
    heading = models.CharField(max_length=200, blank=True)
    subheading = models.CharField(max_length=255, blank=True)
    body = models.TextField(blank=True, help_text="Section copy.")
    image = FilerImageField(
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="page_section_images",
    )
    cta_label = models.CharField(
        max_length=100,
        blank=True,
        help_text="Optional button text, e.g. Learn more.",
    )
    cta_url = models.CharField(
        max_length=500,
        blank=True,
        validators=[validate_safe_url],
        help_text="Optional button target: a path (/hire-talent) or full URL.",
    )
    order = models.PositiveIntegerField(
        default=0,
        help_text="Lower numbers appear first on the page.",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "page section"
        verbose_name_plural = "page sections"

    def __str__(self):
        return self.heading or f"Section {self.pk} of {self.page.title}"


class FaqCategory(OrderedContent):
    """A themed group of FAQ questions (e.g. "The Piscine").

    The FAQ content backs both the website and the WhatsApp assistant, so this
    is the single source of truth for support answers. Editors manage it from
    the admin; the assistant reads the active rows through
    :mod:`whatsapp_bot.retrieval`.
    """

    slug = models.SlugField(max_length=120, unique=True)
    title = models.CharField(max_length=200)
    blurb = models.CharField(
        max_length=255,
        blank=True,
        help_text="Short description shown under the title.",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Uncheck to hide this group from the website and the assistant.",
    )

    class Meta(OrderedContent.Meta):
        verbose_name = "FAQ category"
        verbose_name_plural = "FAQ categories"

    def __str__(self):
        return self.title


class FaqItem(OrderedContent):
    """One question and its answer.

    ``keywords`` holds extra comma-separated search terms that help the WhatsApp
    assistant match a visitor's free-text message to this answer when the
    question wording alone is not enough.
    """

    category = models.ForeignKey(
        FaqCategory,
        on_delete=models.CASCADE,
        related_name="items",
    )
    question = models.CharField(max_length=300)
    answer = models.TextField(
        help_text="The full answer. Leave a blank line between paragraphs.",
    )
    keywords = models.CharField(
        max_length=500,
        blank=True,
        help_text="Comma-separated extra keywords for the WhatsApp assistant.",
    )
    translations = models.JSONField(
        default=dict,
        blank=True,
        help_text=(
            "Optional translations keyed by language code, e.g. "
            '{"sw": {"question": "...", "answer": "...", "keywords": "..."}}.'
        ),
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Uncheck to hide this Q&A from the website and the assistant.",
    )

    class Meta(OrderedContent.Meta):
        verbose_name = "FAQ item"
        verbose_name_plural = "FAQ items"

    def __str__(self):
        return self.question

    def translation_for(self, language: str) -> dict:
        """Return this item's translation data for ``language`` (may be empty)."""
        data = (self.translations or {}).get(language or "")
        return data if isinstance(data, dict) else {}

    def answer_for(self, language: str) -> str:
        """Return the answer in ``language``, falling back to the default answer."""
        return self.translation_for(language).get("answer") or self.answer


class NewsletterSubscriber(models.Model):
    """An email address that asked to join the Zone01 community list.

    Addresses are normalised to lower case by the API before saving so the
    unique constraint also prevents case-only duplicates. The table never stores
    anything the visitor did not type (no request bodies, headers or scripts),
    and the field is capped at the standard 254-character email length.
    """

    email = models.EmailField(
        max_length=254,
        unique=True,
        help_text="The subscriber's email address.",
    )
    source = models.CharField(
        max_length=32,
        default="footer",
        blank=True,
        help_text="Where the sign-up came from (e.g. footer).",
    )
    is_active = models.BooleanField(
        default=True,
        help_text="Uncheck to stop sending this address the community newsletter.",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "newsletter subscriber"
        verbose_name_plural = "newsletter subscribers"
        indexes = [
            # Keeps the admin's default (trigram) search index-backed.
            GinTrigramIndex(fields=["email"], name="newsletter_email_trgm"),
        ]

    def __str__(self):
        return self.email
