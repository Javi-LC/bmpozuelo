# Balonmano Pozuelo de Calatrava

![Balonmano Pozuelo de Calatrava — public website and editorial CMS](docs/portfolio/header.svg)

A responsive website and editorial CMS built for a handball club in Pozuelo de Calatrava, Spain, as part of an Electronic Commerce course. Fans can look up teams, fixtures, results and club news. Staff can update the same information from Wagtail through an editorial workflow.

**Django 5.2 LTS · Wagtail 7.4 LTS · Python 3.14 · PostgreSQL deployment profile**

[Public website preview](#public-website) · [Editorial workflow](#editorial-workflow) · [Architecture](#architecture) · [Run locally](#run-locally)

## Public website

[![Desktop homepage showing the demo introduction, handball hero image and fixture cards](docs/portfolio/home-desktop.webp)](docs/portfolio/home-desktop.webp)

The public site connects news, teams, fixture details, results and club information. The school section provides practical information and downloads. News has search and filters, matches have a subscribable calendar, and the homepage includes a five-shot challenge. The shop supports a local order and payment demonstration. Production serves the catalogue with ordering disabled. Membership and sponsorship forms collect contact requests for the club to follow up from the CMS. Real payments and online registration require separate work.

| Tablet | Mobile |
| --- | --- |
| [![Tablet fixture calendar with team filter and match cards](docs/portfolio/fixtures-tablet.webp)](docs/portfolio/fixtures-tablet.webp) | [![Mobile homepage showing the collapsed navigation and main calls to action](docs/portfolio/home-mobile.webp)](docs/portfolio/home-mobile.webp) |

The case-study images are browser captures of the running project with a separate demo database. The sample fixtures, results and catalogue entries are fictional. The [hero artwork](docs/portfolio/demo-hero.webp) was generated for the demonstration. The screenshots exclude the supplied player portraits and third-party logos.

## Editorial workflow

Editors manage titles, summaries, images, sections, match information, teams and catalogue entries. The homepage uses a Wagtail StreamField, so editors can reorder or hide sections and add a text block. Editors can also set a title and description for search and sharing.

| Draft | Review |
| --- | --- |
| [![Wagtail article draft with title, summary and save controls](docs/portfolio/cms-draft.webp)](docs/portfolio/cms-draft.webp) | [![Wagtail reviewer can approve and publish the article](docs/portfolio/cms-review.webp)](docs/portfolio/cms-review.webp) |

The deployment can assign review tasks to a publisher group. An editor drafts an entry, then sends it for review. A publisher can approve it, publish edits and withdraw the page. Unpublished pages are excluded from the public content API. [See the published result](docs/portfolio/cms-published.webp) and [staff operating guide](docs/CLUB.md).

## Architecture

![Architecture of the Django public site, Wagtail editorial workspace and read-only content API](docs/portfolio/architecture.svg)

A modular Django application separates accounts, club content, the shop and infrastructure. Django templates render HTML on the server. Wagtail stores content and revision state and hosts the administrative interface. The production profile uses Gunicorn, WhiteNoise, PostgreSQL and a Caddy reverse proxy.

| Content | Editorial model |
| --- | --- |
| Homepage and institutional pages | Configurable blocks, club information, school, catalogue and legal pages. |
| News | Summary, body, date, category, approved image and optional display priority. |
| Teams | Category, season and optional public roster and staff. |
| Matches | Team, opponent, date, venue, confirmation status, score and calendar source. |
| Sponsors | Detail page, approved logo and external link. |
| Products | Catalogue, variants, size guides, member pricing, approved images and a local checkout demonstration. |

The read-only API exposes [public pages](docs/FRONTEND.md#api) via `/api/v2/pages/` and selected club metadata via `/api/v2/club/`. Calendar and supplied content are imported locally and updated in Wagtail. The homepage displays an editorial Instagram selection and supports [optional server-side synchronization](docs/CLUB.md#sincronización-de-instagram). Live synchronization with the club account is pending validation.

## Product and implementation decisions

- **Discoverability.** Editable Wagtail SEO fields feed search and Open Graph metadata. Canonical URLs, a filtered XML sitemap, robots rules and JSON-LD support indexing of public content. Structured data describes the club, articles, teams, matches and catalogue entries. The [digital strategy](docs/ESTRATEGIA-DIGITAL.md) proposes local search themes and indicators for a future launch.
- **Usability.** The supplied design is integrated with actual CMS routes and filtered listings. Local fonts, optimized WebP renditions and focused JavaScript for the mobile menu keep the public frontend independent of a client framework.
- **Publication boundaries.** The API excludes drafts, restricted pages and descendants of withdrawn sections. The site serves approved image renditions through an application route. Image-rights references and original files stay outside the public interface.
- **Operations.** Production configuration requires HTTPS and PostgreSQL. Deployment, backups, restore procedures and administrative access are documented. Final hosting, provider access, club-approved legal texts and media permissions remain launch prerequisites.

[Architecture](docs/ARQUITECTURA.md) · [Operations](docs/OPERACIONES.md) · [Privacy and legal scope](docs/LEGAL.md) · [Launch conditions](docs/LANZAMIENTO.md)

## Run locally

Use [uv](https://docs.astral.sh/uv/getting-started/installation/) from a checkout you have access to. The lockfile fixes the application and development dependencies. The first install requires internet access. Local development uses SQLite.

```sh
uv sync --frozen
cp .env.example .env
uv run python manage.py migrate
uv run python manage.py bootstrap_club
uv run python manage.py import_club_assets --publish
uv run python manage.py createsuperuser
uv run python manage.py runserver
```

Open `http://localhost:8000/` and `http://localhost:8000/admin/`. On Windows, replace `cp` with `Copy-Item` or run [`iniciar-windows.cmd`](iniciar-windows.cmd) to prepare the environment and start both surfaces. If port 8000 is in use, pass `--port 8001`.

`bootstrap_club` prepares empty sections, groups and draft legal pages. The optional import loads the bundled academic material for local review. See the [resource provenance](docs/RECURSOS.md) and [publication audit](docs/PUBLICACION-PORTFOLIO.md) before reusing those assets.

## Evidence and scope

The local review covers a clean install, Django checks, Ruff, automated tests and responsive browser walkthroughs. See [verified results and limitations](docs/VALIDACION-CIERRE.md) for what was exercised and the test conditions. The [academic traceability matrix](docs/CIERRE-ACADEMICO.md) maps the five course topics to the implementation and supporting documents.

The work was developed for a real organization in an academic team context. The supplied visual design and reference material came from the project team or club materials as documented. Git records Javier's work on the Django/Wagtail foundation, editorial models and catalogue, CMS integration of the supplied frontend, deployment and backup tooling, and Windows launcher. The [attribution audit](docs/PUBLICACION-PORTFOLIO.md) gives commit-level evidence and its limits.

[Club dossier, source and current screenshots](docs/entrega/README.md)

Status · locally validated academic project. Production rollout, final club acceptance, image rights and legal and accessibility reviews are pending.
