# fix(security): harden the CMS admin and public deployment

## Summary

Hardens the staff-facing surface and the production defaults without changing
the public content API contract.

## What changed

- **Two-factor authentication for staff.** `config.admin_site.Zone01AdminSite`
  requires an OTP-verified staff session, and `AdminOTPEnforcementMiddleware`
  blocks the django CMS toolbar and API access until enrolment is complete.
  TOTP and backup-code support comes from `django-two-factor-auth`.
- **Hidden admin with a decoy login.** `DJANGO_ADMIN_PATH` moves the admin and
  the 2FA flow to a configurable prefix. When it is moved, the conventional
  `/admin/` path serves a fake login (`admin_honeypot`) that logs the client IP
  and attempted username, never stores a password and never authenticates.
- **Login lockout coverage.** Failed admin and 2FA POSTs are rate-limited per
  client IP, with a `Retry-After` header on a 429.
- **Trusted client IPs.** `NUM_PROXIES` selects the correct right-most
  `X-Forwarded-For` hop so a forged first header cannot bypass throttles. The
  shared `get_client_ip()` helper is also used by the public write endpoints.
- **Browser hardening.** Adds `Permissions-Policy` and
  `X-Permitted-Cross-Domain-Policies` to every response, makes HTTPS redirects
  and secure cookies the default outside DEBUG, and raises the minimum password
  length to 12.
- **CMS hardening.** Anonymous visitors never see the editing toolbar, the
  permission cache is disabled (GHSA-m7hp-ffpv-6jhv workaround) and framing
  defaults to `SAMEORIGIN`.
- **Deployment defaults.** The compose stack refuses to start without an
  explicit `DJANGO_SECRET_KEY`, CI runs `pip-audit`, and the security checklist
  and admin documentation are updated.

## Testing

```bash
cd backend
DATABASE_URL=sqlite:////tmp/zone01-a.sqlite3 \
  python manage.py test core.tests_security core.tests services.tests_talent_requests
ruff check .
```

All 49 targeted tests pass (5 skipped), and `ruff check .` is clean. The
Turnstile tests are added in the stacked follow-up PR.

## Deployment notes

- Run `python manage.py migrate` for the `django_otp`/`two_factor` tables.
- Set `DJANGO_ADMIN_PATH` to a long, unguessable value and enrol every staff
  account on first login.
- Keep the Django origin behind the trusted proxy so `NUM_PROXIES` is accurate.
- Set `DJANGO_SECRET_KEY` before running `docker compose up`.

## Stack

This is the base PR. The Hire Talent Turnstile PR is stacked on this branch.
