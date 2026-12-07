# Hayes Yacht Company website

Static site for [hayesyachtcompany.com](https://hayesyachtcompany.com).

## Local review

From the repository root, build with Jekyll 3.10 (the version used by GitHub Pages) and serve the output locally.

```sh
site_build=$(mktemp -d)
JEKYLL_ENV=development jekyll build --destination "$site_build"
python3 -m http.server 4173 --bind 127.0.0.1 --directory "$site_build"
```

Then open `http://localhost:4173`.

## Checks

```sh
PROVIDER_MODE=mock node --test tests/site.test.mjs prototype/signwell-phase1/tests/*.test.mjs prototype/signwell-phase2/tests/*.test.mjs
```

GitHub Pages builds and publishes `main` from the repository root. Jekyll generates sitemap and indexing metadata at build time. The public site has no runtime package dependencies.

The **Site CI** GitHub Actions workflow runs on pull requests and pushes to `main`. It uses the GitHub Pages gem with Ruby 3.3.4 to build production and preview output in temporary directories, validates both with `tests/check_seo.py`, and runs the site and both prototype test suites in mock mode. CI has read-only repository permissions. It keeps output on the runner and runs without Formspree, Stripe, SignWell, or GA4 credentials or requests.

The artifact check reviews every published file, including static assets. When intentionally adding a public page or asset, update the expected inventory in `tests/check_seo.py`. Jekyll continues to generate the sitemap from the pages that opt into search indexing.

## Sitemap and indexing

For a public HTML page intended for organic search, add `indexable: true` in its front matter and `{% include search-metadata.html %}` in its `<head>`. The template derives both the canonical URL and the sitemap URL from the same page route and production origin. Set `indexable: false` for a public page intended to stay out of search. Leave `lastmod` out until reliable dates for substantive page changes are available.

The sitemap covers the home page, About, Services & Pricing, the three service detail pages, and Free First Visit. Referrals stays reachable from the footer and attributed print QR codes and uses `noindex` for its referred audience.

GitHub Pages excludes `prototype/`, `docs/`, `output/`, and `tests/` from its artifact. Prototype development, review PDFs under `output/`, and local test commands still use the source checkout. The deployment source is a public repository. Keep real customer data, signed agreements, live invitation tokens, and credentials in private systems. Keep the prototypes on loopback. Any future hosted enrollment, payments, agreements, or admin routes need server-side access controls appropriate to the workflow.

Use `JEKYLL_ENV=development` for preview and test builds. Every public HTML page uses `noindex` in this mode, the sitemap has no entries, and `robots.txt` omits the sitemap link. If a preview is hosted, use access controls or a host-wide `X-Robots-Tag: noindex` for files outside the page templates as well.

```sh
production_build=$(mktemp -d)
preview_build=$(mktemp -d)
JEKYLL_ENV=production jekyll build --destination "$production_build"
python3 tests/check_seo.py "$production_build" production
JEKYLL_ENV=development jekyll build --destination "$preview_build"
python3 tests/check_seo.py "$preview_build" preview
```

### Production deployment verification

Run these checks after an approved deployment. CI validates local build output. Production redirects, response headers, and Search Console status require live verification.

1. Confirm that the GitHub Pages build and deployment for the approved `main` commit succeeded and that the custom domain is `hayesyachtcompany.com`. Check **Settings → Pages → Enforce HTTPS**. The audit found that HTTP served the homepage and the `github.io` alias redirected to HTTP. Verify that HTTP, `www`, and the `github.io` alias end at the production HTTPS URL.
2. Fetch `/sitemap.xml` and `/robots.txt` on the production HTTPS host. Expect HTTP 200, valid XML with seven unique URLs at rollout, and `Sitemap: https://hayesyachtcompany.com/sitemap.xml` in `robots.txt`.
3. Fetch each sitemap URL directly. Expect HTTP 200 without a redirect, a self-referencing canonical, crawl permission, and no `noindex` meta tag or `X-Robots-Tag`. Check that `/free-visit` and the original QR URL still land on `/free-visit/` with the query parameters intact.
4. Verify that `/referrals/` and its attributed QR URL return HTTP 200 with `noindex`, and that the public site returns 404 for the former prototype and agreement draft URLs. If later changes add internal review exports, verify that their `/output/` URLs return 404. Check that any hosted preview uses authentication or returns `noindex` on its responses.
5. Check site navigation, assets, and that the three public forms still load their Formspree action and GA4 configuration. Use an approved synthetic test if verifying provider delivery or analytics events in production.

### Google Search Console submission

1. After the production checks pass, sign in to Search Console as an owner of the verified `hayesyachtcompany.com` Domain property or `https://hayesyachtcompany.com/` URL-prefix property.
2. Open **Sitemaps → Add a new sitemap**. Enter `sitemap.xml` if the property prefix is already shown, or enter `https://hayesyachtcompany.com/sitemap.xml` in a full URL field. Select **Submit**.
3. Confirm the status reaches **Success** and check the discovered-page count. Use **URL Inspection → Test live URL** to spot-check the home, services, and free-visit pages. Review the Page indexing report as Google processes the sitemap. [Google Sitemaps report help](https://support.google.com/webmasters/answer/7451001)

## Enrollment prototype

The isolated, local captain-invited Phase 2 enrollment wizard uses simulated signing and payments only. See `prototype/signwell-phase2/README.md` for startup, customer-flow, and test instructions. It is not linked from the public site.

## Formspree acknowledgment

All inquiry forms post asynchronously to the existing Formspree endpoint. The free-first-visit
form is ready for Formspree's account-side autoresponse, but that workflow must be enabled and
verified in the Formspree dashboard. See `docs/formspree-autoresponse.md`.

## Print QR

Print assets and the encoded destination are documented in `assets/qr/README.md`.
