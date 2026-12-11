# Zone01 CMS

Django backend for Zone01, built on **Django** and **django CMS 5 (LTS)** with
**PostgreSQL** as the database. It provides the JSON API and the Django admin.
In the combined deployment the same process also serves the built React SPA,
so the whole product runs as one service.

## Requirements

- Python 3.12+
- PostgreSQL 14+
- Docker (optional, for the bundled Postgres)

## Quick start

```bash
cp .env.example .env          # adjust values as needed
docker compose up -d postgres # start PostgreSQL on :5432
make install                  # create .venv and install dependencies
make migrate                  # create the CMS schema
make superuser                # create your CMS admin login
make run                      # start the site on http://localhost:8000
```

Then:

- Site: http://localhost:8000/
- Admin: http://localhost:8000/admin/
- Health: http://localhost:8000/healthz

Log in at `/admin/`, create a page, and publish it. The CMS toolbar appears on
the frontend when you are logged in, so you can edit content in place.

In production (`DJANGO_DEBUG=false`) staff accounts must enrol a TOTP
authenticator on first login. Set `DJANGO_ADMIN_PATH` to a long, unguessable
path in production; the old `/admin/` path then serves a decoy login that logs
probes. See [`docs/SECURITY.md`](../docs/SECURITY.md) for the full checklist.

## Configuration

Configuration is read from the environment and may be seeded from `.env`.

| Variable               | Default                                              | Description                             |
| ---------------------- | ---------------------------------------------------- | --------------------------------------- |
| `DJANGO_SECRET_KEY`    | dev placeholder                                      | Django secret key                       |
| `DJANGO_DEBUG`         | `false`                                              | Enable debug mode                       |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1`                                | Comma-separated allowed hosts           |
| `DATABASE_URL`         | `postgres://postgres:postgres@localhost:5432/zone01` | PostgreSQL connection URL               |
| `DB_CONN_MAX_AGE`      | `60`                                                 | Seconds to persist DB connections       |
| `APP_VERSION`          | `dev`                                                | Version reported by the health endpoint |
| `DJANGO_ADMIN_PATH`    | `admin`                                              | Admin URL prefix; set a secret value in production (e.g. `zone01-cms-7f3a91`) |
| `DJANGO_ADMIN_2FA`     | `true` when `DJANGO_DEBUG=false`                     | Require TOTP for every staff/admin account |
| `DJANGO_ADMIN_HONEYPOT` | `true` when the admin path is moved                 | Serve a decoy login at the old `/admin/` path and log probes |
| `NUM_PROXIES`          | `1`                                                  | Trusted proxy hops for client-IP extraction |
| `TURNSTILE_SITE_KEY`   | _(empty)_                                            | Cloudflare Turnstile public key for the Hire Talent form; also injected into the SPA as a meta tag |
| `TURNSTILE_SECRET_KEY` | _(empty)_                                            | Turnstile secret; set together with the site key |
| `TURNSTILE_ENABLED`    | `true` when either key is set                        | Force Turnstile verification on/off; a partial configuration fails closed |
| `TURNSTILE_ACTION`     | `talent_request`                                     | Expected widget action; tokens for another action are rejected |
| `TURNSTILE_EXPECTED_HOSTNAME` | _(empty)_                                     | Optional hostname allow-list for tokens |
| `TURNSTILE_VERIFY_URL` | Cloudflare `siteverify` URL                          | Verification endpoint override (tests/proxy) |
| `TURNSTILE_TIMEOUT`    | `5`                                                  | Seconds to wait for Cloudflare verification |
| `API_CORS_ALLOWED_ORIGINS` | localhost + `www.zone01kisumu.ke` origins        | Frontend origins allowed to call `/api/` |
| `API_CORS_ALLOW_ALL`   | `false`                                              | Allow every origin to call `/api/`      |
| `CSRF_TRUSTED_ORIGINS` | _(empty)_                                            | Full origins trusted for admin forms, e.g. `https://zone01-kisumu-api.fly.dev` |
| `BUCKET_NAME`          | _(empty)_                                            | S3/Tigris bucket for uploaded media; empty stores media in `media/` |
| `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` | _(empty)_                     | Bucket credentials (set by `fly storage create`) |
| `AWS_ENDPOINT_URL_S3`  | `https://fly.storage.tigris.dev`                     | S3 endpoint for the bucket              |
| `AWS_S3_CUSTOM_DOMAIN` | `<BUCKET_NAME>.fly.storage.tigris.dev`               | Host used in public media URLs          |
| `FRONTEND_URL`         | `http://localhost:5173`                              | Public URL of the React frontend        |
| `FRONTEND_HEALTH_TIMEOUT` | `5`                                                | Seconds before a frontend check times out |

After the first deploy, set the site domain in **Admin → Sites** to match your
hostname (the default is `example.com`).

## Hire Talent form protection

`POST /api/services/talent-requests/` is public, so it is protected with
Cloudflare Turnstile. The frontend widget sends a short-lived `turnstile_token`;
`services.turnstile.verify()` checks it with Cloudflare **before** the request
is validated, stored or emailed. Checks include the expected `TURNSTILE_ACTION`
and an optional `TURNSTILE_EXPECTED_HOSTNAME`, and tokens are single-use.

Set both `TURNSTILE_SITE_KEY` and `TURNSTILE_SECRET_KEY` in production. The
public key is also injected into the SPA as
`<meta name="turnstile-site-key">`, so the frontend does not need to be rebuilt
when only the key changes (it can alternatively be supplied at build time as
`VITE_TURNSTILE_SITE_KEY`). Leave the keys empty for local development; the
widget is hidden and verification is skipped. If verification is enabled
without a secret, requests fail closed rather than being accepted.

See [`docs/SECURITY.md`](../docs/SECURITY.md#hire-talent-bot-protection-cloudflare-turnstile)
for the full security model and [`docs/DEVELOPMENT_GUIDE.md`](../docs/DEVELOPMENT_GUIDE.md#b10-cloudflare-turnstile-on-the-hire-form)
for setup steps.

## Single-service deployment

From the repository root, `Dockerfile` builds the React SPA into Django and
`docker-compose.yml` runs the whole product plus PostgreSQL:

```bash
# The compose stack runs with DEBUG=false, so it requires a real secret:
DJANGO_SECRET_KEY="$(openssl rand -base64 48)" make docker-up
# http://localhost:8000
```

`render.yaml` deploys the same image as one Render web service. The combined
service serves `/`, `/api/`, `/admin/` and `/static/` from one origin, so no
CORS or separate frontend host is needed.

## Deploying to Fly.io

The backend (`backend/fly.toml`) and the React frontend
(`frontend/fly.toml`) can also deploy as two Fly apps, backed by a third app
running **unmanaged Fly Postgres** (`fly postgres`, not Managed Postgres /
`fly mpg`).
Static files are served by WhiteNoise; uploaded media (filer images,
thumbnails, impact PDFs) is stored in a public Tigris bucket. If you rename
either app, update the hostnames in both `fly.toml` files.

| Fly app             | What it runs                    | Config                       |
| ------------------- | ------------------------------- | ---------------------------- |
| `zone01-kisumu-api` | Django CMS + JSON API           | `backend/fly.toml` |
| `zone01-kisumu-web` | React bundle served by nginx    | `frontend/fly.toml`          |
| `zone01-kisumu-db`  | Unmanaged Postgres (one volume) | created by `fly postgres create` |

### Prerequisites

Install [flyctl](https://fly.io/docs/flyctl/install/) and sign in with
`fly auth login`. All three apps must be in the same Fly organization so the
API can reach the database over the private network.

### 1. Create the backend app

From `backend/`:

```bash
fly launch --no-deploy --copy-config        # creates zone01-kisumu-api from fly.toml
```

### 2. Create the Postgres cluster

```bash
fly postgres create \
  --name zone01-kisumu-db \
  --region jnb \
  --initial-cluster-size 1 \
  --vm-size shared-cpu-1x \
  --volume-size 1
```

Answer **No** if asked to scale to zero; the API cannot start while the
database is asleep. Save the superuser password printed at the end — Fly does
not show it again. Use `--initial-cluster-size 3` for a highly available
cluster (primary plus two replicas).

### 3. Attach it to the backend

```bash
fly postgres attach zone01-kisumu-db --app zone01-kisumu-api
```

This creates a `zone01_kisumu_api` database and user on the cluster and sets
the `DATABASE_URL` secret on the API app, e.g.
`postgres://zone01_kisumu_api:<password>@zone01-kisumu-db.flycast:5432/zone01_kisumu_api?sslmode=disable`.
Traffic stays on Fly's private network, so no public IP is needed on the
database.

### 4. Media bucket and secrets

```bash
fly storage create --public                 # Tigris bucket; sets BUCKET_NAME + AWS_* secrets
fly secrets set DJANGO_SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(50))')"
```

### 5. Deploy the backend

```bash
fly deploy                                  # migrations run as the release command
fly ssh console -C "python manage.py createsuperuser"
```

### 6. Deploy the frontend

From `frontend/`:

```bash
fly launch --no-deploy --copy-config
fly deploy                                  # bakes VITE_API_BASE_URL from fly.toml
```

Finally set the domain in **Admin → Sites**. Later deploys are just
`fly deploy` in each directory.

### Operating the database

Unmanaged Postgres is an ordinary Fly app: **you** are responsible for
backups, version upgrades, scaling and recovery. Useful commands:

```bash
fly postgres connect -a zone01-kisumu-db               # psql shell as postgres
fly status -a zone01-kisumu-db                         # machine and role (primary/replica)
fly volumes list -a zone01-kisumu-db                   # data volume(s)
fly volumes snapshots list <volume-id>                 # daily snapshots (kept 5 days by default)
fly machine restart -a zone01-kisumu-db                # restart the cluster
```

Take your own logical backups as well, since volume snapshots are short-lived
and tied to the volume:

```bash
fly proxy 15432:5432 -a zone01-kisumu-db               # in one terminal
pg_dump "postgres://postgres:<superuser-password>@localhost:15432/zone01_kisumu_api" \
  -Fc -f zone01-$(date +%F).dump                       # in another
```

Restore with `pg_restore -d <url> --clean --no-owner zone01-YYYY-MM-DD.dump`
through the same proxy. To recover from a volume snapshot, create a new
cluster with `fly postgres create --snapshot-id <snapshot-id>` and re-run
`fly postgres attach` against it (detach the old one first with
`fly postgres detach zone01-kisumu-db --app zone01-kisumu-api`).

To grow the disk, run `fly volumes extend <volume-id> --size <GB>`; to give
the database more memory, `fly machine update <machine-id> --vm-memory 1024
-a zone01-kisumu-db`.

### Local backups and restore

The `Makefile` wraps `pg_dump`/`pg_restore` for local and staging use. Both
targets read `DATABASE_URL` from the environment, falling back to `.env`:

```bash
make db-backup                                    # -> backups/zone01-<timestamp>.dump
make db-restore FILE=backups/zone01-2026-10-07-174432.dump
```

`db-restore` drops and recreates the objects in the target database
(`--clean --if-exists`), so **point it at the database you mean to overwrite**.
To rehearse a restore without touching your working database, restore into a
fresh one:

```bash
createdb zone01_restore_test
DATABASE_URL=postgres://postgres:postgres@localhost:5432/zone01_restore_test \
  make db-restore FILE=backups/zone01-2026-10-07-174432.dump
```

Backups accumulate under `backups/` (git-ignored). Verify a restore by comparing
table counts and `django_migrations` between the source and restored databases.

### Hosting on the public domain

The site is served from `https://www.zone01kisumu.ke`, with page URLs like
`https://www.zone01kisumu.ke/about-us`. For that deployment:

- **Backend** — add the domain to `DJANGO_ALLOWED_HOSTS` and (if the frontend is
  served from the same origin) to `API_CORS_ALLOWED_ORIGINS`:

  ```bash
  DJANGO_ALLOWED_HOSTS=www.zone01kisumu.ke,zone01kisumu.ke,localhost,127.0.0.1
  API_CORS_ALLOWED_ORIGINS=https://www.zone01kisumu.ke,https://zone01kisumu.ke
  ```

  The default `API_CORS_ALLOWED_ORIGINS` already includes both domain variants,
  so same-domain deployments work without extra config.

- **Frontend** — point the React app at the API and let it handle the page
  routes. With the API on the same domain this is:

  ```bash
  VITE_API_URL=https://www.zone01kisumu.ke
  ```

  The frontend router maps `/` → `home`, `/about-us` → `about-us`,
  `/community`, `/our-impact`, `/hire-talent` and `/donate` to the matching
  page slug.

## Managing site content

Everything below is edited in the Django admin at `/admin/`. Add or delete
rows directly; the changes appear on the website and the JSON API immediately.

| Admin section              | Fields                                                   |
| -------------------------- | -------------------------------------------------------- |
| **Partners**               | name, logo, information, order                           |
| **Staff**                  | name, role, photo, bio, order                            |
| **News**                   | title (name), image, information, publish toggle, order  |
| **Impact**                 | title (name), image, information, report PDF, publish toggle, order |
| **Pages**                  | title, slug, subtitle, hero image, SEO fields, publish toggle, order |
| **Page sections**          | heading, subheading, body, image, CTA label/URL, order (inline on the page) |
| **Next piscine registration** | on/off toggle, next piscine date, optional message    |
| **Categories**             | name, slug, description (taxonomy for articles)          |
| **Articles**               | title, slug, category, author, summary, body, cover image, status, publish date |
| **Frontend pages**         | label, path, active toggle, order (see below)            |

### Managing frontend pages

The **Pages** section is how the frontend's page content is managed. Each row is
one page — `home`, `about-us`, `community`, `our-impact`, `hire-talent`,
`donate` are created automatically — and its copy is built from any number of
**page sections** edited inline on the same form. Reorder sections with the
`order` field and toggle `is_published` to hide a page from the API.

Add a new page by creating a row with a new `slug`; the frontend can then render
it from `/api/pages/<slug>/`. No code change is needed to manage the copy.

Each **Impact** row may attach an optional PDF report. Upload one with the file
picker, select **Clear** to remove it, or pick a different file to replace it.
The API exposes the download link as `report` (with `report_name`) so the
frontend can offer a "Download report" action on that impact story.

The **Next piscine registration** row is a singleton: toggle `is_active` on to
show the alert under the *Apply now* button on the frontend, and off to hide it.
Set `next_piscine_date` to the date the next piscine starts.

**Categories** and **Articles** form the editorial stream that public content
pages are generated from. Group articles under a **Category**, then set an
**Article**'s `status` to move it from *Draft* through *In review* to
*Published*, and set `published_at` to control when it goes live. Articles are
not part of the JSON API yet; they back the content pages only.

## Monitoring the frontend

Set `FRONTEND_URL` to the hosted React app, then open **Admin → Frontend
status** (also linked from a module on the admin dashboard). The page checks the
frontend root plus every active **Frontend pages** row — the monitor list, which
is separate from the CMS **Pages** — and reports UP/DOWN, HTTP status and
latency for each. Use **Manage pages** to add or remove the paths that get
checked (`/about`, `/community`, `/register`, ...); each path is joined onto
`FRONTEND_URL`. The checks run server-side and are staff-only.

## WhatsApp FAQ assistant

The backend can answer WhatsApp messages automatically using the FAQ content.
Incoming messages hit a webhook at `/webhooks/whatsapp/`, are matched against
the active `FaqItem` rows, and answered with the closest match (or a fallback).
There is no external AI dependency — see
[`whatsapp_bot/README.md`](whatsapp_bot/README.md) for the full setup
(Meta credentials, webhook configuration, dry-run testing, tuning).

Quick start:

```bash
.venv/bin/python manage.py seed_faqs     # load the FAQ knowledge base
```

Then fill in the `WHATSAPP_*` variables in `.env` and point Meta at
`https://<your-host>/webhooks/whatsapp/`. Conversations are visible read-only
under **Admin → WhatsApp assistant**.

## Content API

The React frontend reads this JSON API. Most endpoints are read-only `GET`;
`POST` is limited to the public write endpoints below. CORS is controlled by
`API_CORS_ALLOWED_ORIGINS`.

| Endpoint           | Returns                                              |
| ------------------ | ---------------------------------------------------- |
| `/api/content/`    | everything in one request (partners, staff, news, impact, projects, piscine, pages, faqs) |
| `/api/partners/`   | partner list                                         |
| `/api/staff/`      | staff list                                           |
| `/api/news/`       | published news list                                  |
| `/api/impact/`     | published impact list (includes `report` download URL)|
| `/api/projects/`   | active projects with image, founders, cohort, tech and website link |
| `/api/piscine/`    | next-piscine toggle, date and message                |
| `/api/pages/`      | published pages with their sections                  |
| `/api/pages/<slug>/` | a single page by slug, e.g. `/api/pages/about-us/` |
| `/api/faqs/`       | active FAQ categories with their questions/answers   |
| `/api/services/`   | Hire Talent service catalogue                        |

Public write endpoints (validated, length-capped and per-IP throttled):

| Endpoint | Accepts |
| -------- | ------- |
| `POST /api/applicants/` | `name`, `email`, `phone`, `choice`, `motivation` |
| `POST /api/newsletter/` | `email` |
| `POST /api/services/talent-requests/` | shortlist request fields plus `turnstile_token` (verified first) |

Example:

```bash
curl http://localhost:8000/api/content/
```


## How the CMS is wired

- **Templates** live in `templates/`. `base.html` extends django CMS's Bootstrap 5
  base and defines the `"Page Content"` placeholder. Templates are selectable per
  page via `CMS_TEMPLATES` in `config/settings.py`. See
  [`templates/README.md`](templates/README.md) for a full guide to the CMS page
  template.
- **Pages** are created in the admin and can be arranged into a menu tree.
- **Plugins** (text, image, card, grid, accordion, etc.) are provided by
  `djangocms-text` and `djangocms-frontend` and are added to placeholders in the
  toolbar.
- **Media** uploads are managed by `django-filer` and served from `media/`.
- **Versioning** is provided by `djangocms-versioning`, so drafts and published
  versions are tracked separately.
- **Admin theming** uses `djangocms-simple-admin-style` on top of Django's
  built-in admin. The former custom `templates/admin/` overrides and
  `static/admin/css/zone01_admin.css` theme were removed, so the admin now
  renders with the default simple-admin style and the branding set in
  `config/urls.py`.

To add a placeholder, edit `templates/base.html` and use:

```django
{% load cms_tags %}
{% placeholder "Section Name" %}
```

## Admin search

Changelist search is backed by PostgreSQL's `pg_trgm` extension:

- `core/lookups.py` renders `icontains` as `ILIKE`. Django's default
  `UPPER(col) LIKE UPPER('%term%')` cannot use a trigram index, which silently
  turned every search into a sequential scan.
- `core/indexes.py` provides `GinTrigramIndex`, a `GinIndex` with the
  `gin_trgm_ops` operator class. Searchable models declare one per searched
  column in `Meta.indexes`; migrations enable the extension first.
- `core/search.py` provides `TrigramSearchMixin`, which adds a `SIMILARITY()`
  score so the closest match is listed first instead of falling back to the
  model's default ("newest first") ordering. An explicit column sort, and any
  database other than PostgreSQL, leave the default behaviour untouched.

Ranking only reorders results — the set of matches is exactly what Django's own
search returns. Measured on 220k applicants, a selective search went from a
426 ms parallel sequential scan to a 31 ms bitmap index scan.

### Making a field searchable

1. Add the column to the admin's `search_fields` (and `trigram_search_fields`
   if you want it scored).
2. Add a `GinTrigramIndex` for that column in the model's `Meta.indexes`.
3. `make makemigrations && make migrate`.

Steps 1 and 2 must stay in step: the admin ORs the term across every search
field, so a single unindexed column makes PostgreSQL scan the whole table for
every query. `SearchIndexCoverageTests` in `core/tests.py` fails the build if
they drift apart.

Terms shorter than three characters cannot form a trigram, so they still fall
back to a sequential scan — this is a property of `pg_trgm`, not of the setup.

## Project layout

```
backend/
├── manage.py
├── config/               # settings, URLs, WSGI/ASGI
├── core/                 # health endpoint + frontend status board
├── templates/            # CMS page templates (base.html, ...)
├── static/               # project static assets
├── requirements.txt
└── requirements-dev.txt
```

## Database

PostgreSQL is the database for every environment. Locally it is provided by the
bundled `docker-compose.yml`; CI starts a `postgres:16` service.

```bash
docker compose up -d postgres          # start PostgreSQL
make migrate                           # apply migrations
make check                             # system + migration drift checks
make makemigrations                    # create migrations after model changes
```

## Make targets

```bash
make help        # list targets
make install     # create venv and install dev dependencies
make migrate     # apply migrations
make run         # run the dev server
make test        # run the test suite
make lint        # ruff check
make fmt         # ruff format
make check       # Django system + migration drift checks
make superuser   # create a CMS admin user
make static      # collect static files
```

## CI

`.github/workflows/backend-ci.yml` runs ruff lint/format checks, Django system
and migration checks, and the test suite against a `postgres:16` service for
changes under `backend`.
