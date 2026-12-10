# Security Measures

This document describes the protections in place for the Zone01 website and
the checks required before a production deployment.

## Public write endpoints

| Endpoint | What it accepts | Protections |
| --- | --- | --- |
| `POST /api/applicants/` | One application | JSON only, model/serializer validation, 5,000-character motivation cap, single-line name/phone, NUL/line-break rejection, per-IP throttle (`20/hour`) |
| `POST /api/newsletter/` | One email address | JSON only, email format and 254-character cap, lower-cased before storage, per-IP throttle (`30/hour`), no email enumeration |
| `POST /api/services/talent-requests/` | One employer shortlist request | JSON only, every field length-capped, choice/count/date validation, line-break rejection, per-IP throttle (`10/hour`), stored before the notification email is sent |
| `POST /webhooks/whatsapp/` | Meta webhook events | `X-Hub-Signature-256` verification (fails closed when the app secret is missing in production), 1 MB body cap, collection/message caps, per-sender rate limit, text/ID length caps |
| `POST /admin/community-upload/` | CKEditor uploads | Staff session required, attack-surface reduced with an `Origin` check, extension allow-list, 10 MB limit, UUID-prefixed safe filename |

All database access uses the Django ORM with bound parameters. No public
endpoint accepts raw SQL or interpolates user input into a query.

## Global settings

- Production refuses to start with a placeholder `DJANGO_SECRET_KEY`.
- `DEBUG` defaults to false.
- Request bodies are capped at 1 MB; form field counts are capped.
- HSTS, secure cookies, `SameSite=Lax`, content-type sniffing protection,
  strict referrer policy, COOP and clickjacking protection are enabled outside
  local development.
- CORS credentials are disabled by default and `API_CORS_ALLOW_ALL` is rejected
  in production.
- The SPA is served with a Content-Security-Policy whose script allow-list is
  `'self'` plus the hash of the structured-data block.

## Admin

- Failed `/admin/login/` attempts are counted per client IP and lock out after
  `ADMIN_LOGIN_MAX_ATTEMPTS` (default 10) for `ADMIN_LOGIN_LOCKOUT_SECONDS`
  (default 300). A successful redirect resets the counter.
- Django password validators are enabled.
- CMS rich-text (`CommunityPost.body`) is sanitized by `djangocms_text`/`nh3`
  on save before it is rendered with `dangerouslySetInnerHTML`.
- CMS-managed link fields (`SiteLink.url`, `PageSection.cta_url`) only accept
  internal paths, fragments, or `http`, `https`, `mailto` and `tel` URLs, so a
  compromised editor account cannot inject `javascript:` links.
- Uploaded SVG service icons reject scripts, event handlers and other active
  content, and are limited to 2 MB.

## Email safety

- Applicant names and employer organisation names are collapsed to a single
  line before they are used in email subjects, preventing header injection.
- Applicant and talent-request notifications are best-effort: the database row
  is saved first, and a mail failure is logged rather than returning a 500.
- The talent-request inbox is configurable with `TALENT_REQUEST_EMAIL`; the
  sender address is `DEFAULT_FROM_EMAIL`.

## Frontend

- React escapes all rendered text. The only HTML injection point
  (`story-dialog.jsx`) receives sanitized CMS HTML.
- External links opened in a new tab use `rel="noopener noreferrer"`.
- The application and talent forms validate and length-cap input on the client
  as well as the server; the server remains the source of truth.
- `robots.txt` disallows `/admin/` and `/webhooks/`.

## Required production environment

```dotenv
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=<long random value>
DJANGO_SECURE_SSL_REDIRECT=true
DJANGO_ALLOWED_HOSTS=<public hostnames>
CSRF_TRUSTED_ORIGINS=https://<public origin>
API_CORS_ALLOWED_ORIGINS=https://<frontend origin>
WHATSAPP_APP_SECRET=<Meta app secret>
WHATSAPP_REQUIRE_SIGNATURE=true
TALENT_REQUEST_EMAIL=talent@zone01kisumu.ke
DEFAULT_FROM_EMAIL=noreply@zone01kisumu.ke
```

Run `python manage.py migrate` after deploying so the newsletter, talent-request
and link-validator migrations are applied.

## Operational recommendations

- Terminate TLS at the edge and force HTTPS (Fly and Render do this).
- Use a shared cache (for example Redis) so DRF and WhatsApp throttles apply
  across every Gunicorn worker; the default local-memory cache is per process.
- Configure the SMTP account with TLS and SPF/DKIM for the sending domain.
- After setting the WhatsApp secrets, run `python manage.py whatsapp_check` and
  `python manage.py check --deploy`; both flag missing webhook/send credentials.
- Keep `pip`/`npm` dependencies patched and run `pip-audit` and `npm audit` in
  CI.
- Consider MFA for CMS/admin accounts and a WAF or edge rate limit for public
  GET endpoints.
- Serve user-uploaded media from a separate origin (the S3/Tigris bucket does
  this in production) to isolate any future file-content issue from the site
  origin.
