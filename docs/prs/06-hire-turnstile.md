# feat(hire): protect the talent shortlist form with Cloudflare Turnstile

## Summary

Adds Cloudflare Turnstile to the employer shortlist form on `/hire`. The
browser solves the challenge before the form can be submitted, and the Django
API verifies the token with Cloudflare before validating, storing or emailing
anything.

## What changed

- **Frontend widget.** `frontend/src/components/turnstile.jsx` loads Turnstile
  explicitly, handles success/expiry/errors and can be reset.
  `hire-request.jsx` renders it under **Security check**, blocks submission
  until a token exists, sends `turnstile_token`, and refreshes the challenge
  after failed or throttled submissions.
- **Runtime site key.** `frontend/src/lib/turnstile.js` reads
  `VITE_TURNSTILE_SITE_KEY`, falling back to a
  `<meta name="turnstile-site-key">` tag injected by Django from
  `TURNSTILE_SITE_KEY`. One image can therefore serve multiple environments.
- **Server-side verification.** `services.turnstile.verify()` checks the token
  with Cloudflare, including the expected `TURNSTILE_ACTION`
  (`talent_request`) and an optional hostname allow-list. Tokens are
  single-use. A missing secret, network error or malformed response fails
  closed.
- **CSP and build wiring.** The SPA CSP allows the Turnstile script and iframe.
  The Docker build accepts `VITE_TURNSTILE_SITE_KEY`; `make build` forwards it.
- **Tests.** Coverage for disabled mode, missing/oversized tokens, failed
  verification, action/hostname mismatch, replayed requests and the API
  behaviour when a token is missing or invalid.
- **Documentation.** Backend, frontend, security and developer docs cover the
  flow, configuration and troubleshooting.

## Configuration

```dotenv
TURNSTILE_SITE_KEY=<public site key>
TURNSTILE_SECRET_KEY=<secret key>
```

Then either let Django inject the public key into the SPA, or build the
frontend with `VITE_TURNSTILE_SITE_KEY=<public site key>`. Leaving both keys
empty hides the widget and disables verification for local development.

## Testing

```bash
cd backend
DATABASE_URL=sqlite:////tmp/zone01-b.sqlite3 \
  python manage.py test services.tests_turnstile \
  services.tests_talent_requests core.tests
ruff check .

cd frontend
npx eslint src/components/turnstile.jsx \
  src/components/hire-request.jsx src/lib/turnstile.js
npm run build
```

`npm run build` passes (all eight prerendered routes). The repository-wide
`npm run lint` still reports pre-existing issues in unrelated Impact/Startups
components; the files changed by this PR lint clean.

## Stack

Stacked on `security/admin-hardening` because the Turnstile meta injection and
client-IP helper come from that PR. Retarget to `develop` after the base PR
merges.
