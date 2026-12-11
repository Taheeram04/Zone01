# Zone01 frontend

The public Zone01 Kisumu website: a React 19 + Vite 8 + Tailwind 4
single-page application. In production Django serves the built bundle from
`backend/frontend_dist`, together with the JSON API and the CMS admin.

## Quick start

```bash
npm install
cp .env.example .env
npm run dev        # http://localhost:5173
```

The dev server proxies `/api` to Django on `http://127.0.0.1:8000`, so run the
backend alongside it (`make dev` from the repository root starts both).

## Environment

Vite variables are baked into the bundle at **build time**; changing them
requires a rebuild or redeploy.

| Variable | Default | Purpose |
| -------- | ------- | ------- |
| `VITE_API_BASE_URL` | _(empty)_ | Backend origin. Empty uses the dev proxy / same-origin production build. |
| `VITE_TURNSTILE_SITE_KEY` | _(empty)_ | Cloudflare Turnstile public site key for the Hire Talent form. |

`VITE_TURNSTILE_SITE_KEY` is optional at build time: when the SPA is served by
Django, `core.views.spa` injects a `<meta name="turnstile-site-key">` tag from
the backend's `TURNSTILE_SITE_KEY` setting instead. That lets one image serve
several environments without rebuilding.

## Cloudflare Turnstile (Hire Talent form)

The “Request a talent shortlist” form on `/hire` is protected by Cloudflare
Turnstile.

- `src/components/turnstile.jsx` loads the Turnstile script, renders the
  widget, and reports success, expiry and errors.
- `src/components/hire-request.jsx` renders the widget under **Security
  check**, blocks submission until a token is present, sends the token as
  `turnstile_token`, and resets the challenge after a failed submission.
- `src/lib/turnstile.js` resolves the public key from
  `VITE_TURNSTILE_SITE_KEY` or the Django-injected meta tag.

The backend verifies the token against Cloudflare before validating, storing or
emailing a request (`backend/services/turnstile.py`). Tokens are single-use and
are checked against the expected action and (optionally) hostname.

### Enabling it

1. Create a widget in the Cloudflare dashboard under **Turnstile → Add widget**
   and add the site hostnames.
2. Configure the backend with
   `TURNSTILE_SITE_KEY=<public key>` and
   `TURNSTILE_SECRET_KEY=<secret key>`.
3. Either set `VITE_TURNSTILE_SITE_KEY=<public key>` for the build, or let
   Django inject the public key at runtime.
4. Rebuild the frontend (`npm run build`) or redeploy.

When no public key is available the widget is hidden and local development
works without Cloudflare credentials. Do not rely on that in production: the
backend should always have both keys so it can verify every token.

See [`docs/SECURITY.md`](../docs/SECURITY.md) for the security model and
[`docs/DEVELOPMENT_GUIDE.md`](../docs/DEVELOPMENT_GUIDE.md) for full setup
instructions.

## Scripts

| Script | Purpose |
| ------ | ------- |
| `npm run dev` | Vite dev server with HMR and the `/api` proxy |
| `npm run build` | Production build in `dist/` |
| `npm run preview` | Serve the production build locally |
| `npm run lint` | Run ESLint over `src/` |

## Routes

| Path | Page |
| ---- | ---- |
| `/` | Home |
| `/about` | About Us |
| `/community` | Community hub |
| `/community/news` | All community news |
| `/community/events` | All community events |
| `/community/blogs` | All community blogs |
| `/faq` | FAQs |
| `/hire` | Hire Talent services and employer shortlist form |
| `/impact` | Our Impact |
| `/register` | Registration page |
| `/donate`, `*` | Coming soon placeholder |

## Production build

```bash
npm run build
```

From the repository root, `make build` builds with `VITE_BASE=/static/` and
copies the output into `backend/frontend_dist` so Django can serve the SPA.
