# Security Measures

This document describes the protections in place for the Zone01 website and
the checks required before a production deployment.

## Public write endpoints

| Endpoint | What it accepts | Protections |
| --- | --- | --- |
| `POST /api/applicants/` | One application | JSON only, model/serializer validation, 5,000-character motivation cap, single-line name/phone, NUL/line-break rejection, per-IP throttle (`20/hour`) |
| `POST /api/newsletter/` | One email address | JSON only, email format and 254-character cap, lower-cased before storage, per-IP throttle (`30/hour`), no email enumeration |
| `POST /api/services/talent-requests/` | One employer shortlist request | Cloudflare Turnstile token verified server-side (fails closed; action/hostname checked), JSON only, every field length-capped, choice/count/date validation, line-break rejection, per-IP throttle (`10/hour`), stored before the notification email is sent |
| `POST /webhooks/whatsapp/` | Meta webhook events | `X-Hub-Signature-256` verification (fails closed when the app secret is missing in production), 1 MB body cap, collection/message caps, per-sender rate limit, text/ID length caps |
| `POST /<admin path>/community-upload/` | CKEditor uploads | Staff session required, attack-surface reduced with an `Origin` check, extension allow-list, 10 MB limit, UUID-prefixed safe filename |

All database access uses the Django ORM with bound parameters. No public
endpoint accepts raw SQL or interpolates user input into a query.

## Hire Talent bot protection (Cloudflare Turnstile)

The employer shortlist form on `/hire` renders a Cloudflare Turnstile widget
when a public site key is available. The key comes from
`VITE_TURNSTILE_SITE_KEY` at frontend build time, or from the
`<meta name="turnstile-site-key">` tag that Django injects from
`TURNSTILE_SITE_KEY` when it serves the SPA. The public key is not a secret;
`TURNSTILE_SECRET_KEY` never leaves the backend.

Submission flow:

1. The browser solves the challenge and the widget returns a short-lived token.
2. The form posts the token as `turnstile_token`; submission is blocked until
   a token exists.
3. `POST /api/services/talent-requests/` calls
   `services.turnstile.verify()` **before** validating, storing or emailing
   anything. The server checks the token with Cloudflare, including the
   expected `TURNSTILE_ACTION` (`talent_request`) and the optional
   `TURNSTILE_EXPECTED_HOSTNAME`.
4. Tokens are single-use. A rejected, expired or failed request resets the
   widget so the visitor can obtain a fresh token.

Verification fails **closed** on a missing secret, network error, malformed
response or rejected token. The token is never logged or stored. The SPA CSP
allows the Turnstile script (`script-src`) and challenge iframe (`frame-src`)
from `https://challenges.cloudflare.com`.

For local development and tests, leave both keys empty (the widget is hidden
and verification is skipped), or set `TURNSTILE_ENABLED=false`. Production
should always set both keys. Coverage lives in
`backend/services/tests_turnstile.py` and
`backend/services/tests_talent_requests.py`.

### Enabling Turnstile

1. In the Cloudflare dashboard, open **Turnstile → Add widget** and add the
   production hostnames (and `localhost` if you want to test the widget
   locally).
2. Set `TURNSTILE_SITE_KEY` and `TURNSTILE_SECRET_KEY` in the backend
   environment.
3. Either let Django inject the public key into the SPA, or build the frontend
   with the same public key in `VITE_TURNSTILE_SITE_KEY`.
4. Submit the Hire Talent form in production and confirm the challenge appears
   and the request succeeds. Watch for `Turnstile` warnings in the backend log
   if verification fails.

## Global settings

- Production refuses to start with a placeholder `DJANGO_SECRET_KEY`
  (including the former docker-compose fallback).
- `DEBUG` defaults to false; `SECURE_SSL_REDIRECT` defaults to `true` outside
  DEBUG, and the compose stack requires an explicit secret.
- Request bodies are capped at 1 MB; form field counts are capped.
- HSTS, secure cookies, `SameSite=Lax`, `HttpOnly` session cookies,
  content-type sniffing protection, strict referrer policy, COOP and
  clickjacking protection are enabled outside local development.
- A `Permissions-Policy` header disables camera, microphone, geolocation,
  payment, USB and related browser features the site does not use, and
  `X-Permitted-Cross-Domain-Policies: none` is sent on every response.
- Client IPs come from the right-most `X-Forwarded-For` entry based on
  `NUM_PROXIES` (default 1 for Render/Fly), so a forged first header cannot
  bypass per-IP throttles. Set it to 0 when Django is exposed directly.
- Passwords must be at least 12 characters and pass Django's similarity,
  common-password and numeric validators.
- CORS credentials are disabled by default and `API_CORS_ALLOW_ALL` is rejected
  in production.
- The SPA is served with a Content-Security-Policy whose script allow-list is
  `'self'`, Cloudflare Turnstile and the hash of the structured-data block;
  Turnstile's iframe is allowed by `frame-src`.

## Admin

- Set `DJANGO_ADMIN_PATH` to a long, unguessable value in production. The
  admin and the two-factor login flow move to that prefix; the conventional
  `/admin/` path serves a decoy login (`DJANGO_ADMIN_HONEYPOT=true`) that logs
  the client IP and attempted username but never authenticates or stores a
  password.
- Two-factor authentication is required for every staff account when
  `DJANGO_ADMIN_2FA` is true (the default outside DEBUG). The custom admin site
  (`config.admin_site.Zone01AdminSite`) is an `AdminSiteOTPRequired`, so an
  unverified session cannot load any admin view. `AdminOTPEnforcementMiddleware`
  also blocks the django CMS toolbar and public pages for unverified staff until
  they finish TOTP enrolment at `/<admin path>/account/two_factor/setup/`.
- Failed admin and two-factor login attempts are counted per client IP and lock
  out after `ADMIN_LOGIN_MAX_ATTEMPTS` (default 10) for
  `ADMIN_LOGIN_LOCKOUT_SECONDS` (default 300), with a `Retry-After` header. A
  successful redirect resets the counter.
- `CMS_TOOLBAR_ANONYMOUS_ON = False`, so anonymous visitors never see the
  editing toolbar even with `?edit`. `CMS_DEFAULT_X_FRAME_OPTIONS` and
  `X_FRAME_OPTIONS` are `SAMEORIGIN` because the CMS toolbar uses a same-origin
  sideframe; cross-origin framing stays blocked.
- Django password validators are enabled, with a 12-character minimum.
- CMS rich-text (`CommunityPost.body`) is sanitized by `djangocms_text`/`nh3`
  on save before it is rendered with `dangerouslySetInnerHTML`.
- CMS-managed link fields (`SiteLink.url`, `PageSection.cta_url`) only accept
  internal paths, fragments, or `http`, `https`, `mailto` and `tel` URLs, so a
  compromised editor account cannot inject `javascript:` links.
- Uploaded SVG service icons reject scripts, event handlers and other active
  content, and are limited to 2 MB.

### Enrolling staff in two-factor authentication

Set `DJANGO_ADMIN_PATH` first, then have each editor open
`/<admin path>/account/login/`, enter their username/password and scan the
one-time QR code with an authenticator app. Backup codes are available at
`/<admin path>/account/two_factor/backup/tokens/`. Run `python manage.py
migrate` after upgrading so the `django_otp` and `two_factor` tables exist.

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
DJANGO_ADMIN_PATH=<long unguessable path, e.g. zone01-cms-7f3a91>
DJANGO_ADMIN_2FA=true
NUM_PROXIES=1
TURNSTILE_SITE_KEY=<Cloudflare public site key>
TURNSTILE_SECRET_KEY=<Cloudflare secret key>
TURNSTILE_ACTION=talent_request
CSRF_TRUSTED_ORIGINS=https://<public origin>
API_CORS_ALLOWED_ORIGINS=https://<frontend origin>
WHATSAPP_APP_SECRET=<Meta app secret>
WHATSAPP_REQUIRE_SIGNATURE=true
TALENT_REQUEST_EMAIL=talent@zone01kisumu.ke
DEFAULT_FROM_EMAIL=noreply@zone01kisumu.ke
```

The frontend build must also receive the public key:
`VITE_TURNSTILE_SITE_KEY=<Cloudflare public site key>`. For the single-service
Docker/Render build pass it as a build argument:
`docker build --build-arg VITE_TURNSTILE_SITE_KEY=...`, or export it before
`make frontend`.

Run `python manage.py migrate` after deploying so the newsletter,
talent-request, link-validator, `django_otp` and `two_factor` migrations are
applied.

## Operational recommendations

- Terminate TLS at the edge and force HTTPS (Fly and Render do this).
- Use a shared cache (for example Redis) so DRF and WhatsApp throttles apply
  across every Gunicorn worker; the default local-memory cache is per process.
- Configure the SMTP account with TLS and SPF/DKIM for the sending domain.
- After setting the WhatsApp secrets, run `python manage.py whatsapp_check` and
  `python manage.py check --deploy`; both flag missing webhook/send credentials.
- Keep `pip`/`npm` dependencies patched. CI now runs `pip-audit` against the
  pinned backend requirements; run `npm audit` for the frontend too.
- django CMS 5.0.13 still has GHSA-m7hp-ffpv-6jhv (cross-site permission-cache
  disclosure) with no fixed 5.0.x release. The project is single-site and sets
  `CMS_CACHE_DURATIONS["permissions"] = 0` to remove the affected cache; this
  advisory is explicitly ignored in CI until a patched release is available.
- Enrol every staff account in TOTP and store backup codes offline. If an
  authenticator is lost, use a backup code or reset the device from a trusted
  shell; do not disable 2FA globally as a routine workaround.
- Keep the Django origin unreachable except through the trusted proxy so
  `X-Forwarded-For`/`NUM_PROXIES` cannot be spoofed.
- If you deploy the React frontend and Django as separate hosts (the Fly
  split setup), add the chosen `DJANGO_ADMIN_PATH` prefix to the frontend
  nginx proxy; otherwise the admin is only reachable on the API hostname.
- Consider a WAF or edge rate limit for public GET endpoints and periodic
  review of the admin honeypot log (`Admin honeypot probe ...`).
- Serve user-uploaded media from a separate origin (the S3/Tigris bucket does
  this in production) to isolate any future file-content issue from the site
  origin.
