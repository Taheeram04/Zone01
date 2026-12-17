"""Admin configuration for the Hire Talent service catalogue."""

from django.contrib import admin

from services.models import Service, TalentRequest


@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ("title", "name", "category", "order", "created_at")
    list_filter = ("category",)
    search_fields = ("name", "title", "description")
    prepopulated_fields = {"slug": ("name",)}
    ordering = ("category", "order", "name")
    readonly_fields = ("created_at",)
    fieldsets = (
        (
            None,
            {
                "fields": (
                    "title",
                    "name",
                    "slug",
                    "category",
                    "description",
                )
            },
        ),
        (
            "Presentation",
            {
                "fields": ("image", "order"),
                "description": (
                    "The image is shown beside the service and in the "
                    "technologies grid. Content appears on /hire."
                ),
            },
        ),
        ("Metadata", {"fields": ("created_at",), "classes": ("collapse",)}),
    )


@admin.register(TalentRequest)
class TalentRequestAdmin(admin.ModelAdmin):
    """Employer shortlist requests submitted from the Hire Talent page."""

    list_display = (
        "organisation",
        "name",
        "email",
        "people",
        "employment",
        "status",
        "created_at",
    )
    list_editable = ("status",)
    list_filter = ("status", "employment", "arrangement")
    search_fields = ("organisation", "name", "email", "roles", "skills")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("-created_at",)
    fieldsets = (
        (
            "Request",
            {
                "fields": (
                    "organisation",
                    "name",
                    "email",
                    "roles",
                    "skills",
                    "people",
                    "employment",
                    "arrangement",
                    "start_date",
                    "notes",
                )
            },
        ),
        ("Follow-up", {"fields": ("status",)}),
        ("Metadata", {"fields": ("created_at", "updated_at"), "classes": ("collapse",)}),
    )
