"""URL routes for the content JSON API.

Every route is read-only except ``newsletter/``, the throttled public sign-up
endpoint used by the website footer.
"""

from django.urls import path

from content import api, views

app_name = "content_api"

urlpatterns = [
    path("newsletter/", views.NewsletterSubscribeView.as_view(), name="newsletter-subscribe"),
    path("content/", api.content_index, name="content-index"),
    path("partners/", api.partner_list, name="partner-list"),
    path("staff/", api.staff_list, name="staff-list"),
    path("news/", api.news_list, name="news-list"),
    path("impact/", api.impact_list, name="impact-list"),
    path("reports/", api.report_list, name="report-list"),
    path("jobs/", api.job_list, name="job-list"),
    path("projects/", api.project_list, name="project-list"),
    path("community/", api.community_list, name="community-list"),
    path("links/", api.link_list, name="link-list"),
    path("piscine/", api.piscine_detail, name="piscine-detail"),
    path("faqs/", api.faq_list, name="faq-list"),
    path("pages/", api.page_list, name="page-list"),
    path("pages/<slug:slug>/", api.page_detail, name="page-detail"),
]
