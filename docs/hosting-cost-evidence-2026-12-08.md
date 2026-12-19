# Hosting cost evidence review — 2026-12-08

## Scope and decision

This review evaluates whether a zero-cost static-only demo host can be approved under the strict requirement: €0, no card, non-metered, and no credible surprise-bill route. No account was created, no credentials were entered, and no deployment was attempted.

**Decision: no provider is approved in this review.** Cloudflare's official documentation supports free/unlimited static-asset requests, but the sources inspected do not establish the required no-card onboarding condition or eliminate every billing/plan-change risk for this specific account. Static hosting remains a candidate for later verification, not an authorized target. No public backend is permitted.

## Primary-source evidence

### Cloudflare Workers static assets

- Cloudflare says requests served as static assets are free and unlimited, and there is no additional asset-storage cost: https://developers.cloudflare.com/workers/static-assets/billing-and-limitations/ (last updated 2026-11-12).
- The same documentation distinguishes requests invoking Worker code from static asset requests; Worker invocations are subject to Workers pricing. Avoid Functions, SSR, API routes, and any request routing that invokes a Worker.
- Cloudflare Workers Free limits include 100,000 requests/day and 10 ms CPU per invocation; the Free and Paid plans are distinct. See https://developers.cloudflare.com/workers/platform/limits/ (last updated 2026-11-25).
- Cloudflare pricing states Workers Paid has a minimum $5/month account charge and overage charges can apply; do not select or enable Paid: https://developers.cloudflare.com/workers/platform/pricing/ (last updated 2026-10-02).

These facts support only a narrow technical possibility: static files served without Worker execution can have no usage charge under the documented Free static-asset model. They do **not** prove no-card signup for this account, no future plan migration, no account-level billing risk, or the absence of all surprise-bill paths.

## Rejected or unsuitable shortcuts

- GitHub Pages is not suitable for a HORECA business demo: GitHub's official limits prohibit use as free hosting for an online business, e-commerce site, or commercial SaaS, and advise against sensitive transactions: https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits.
- Do not infer safety from third-party hosting comparisons or promotional free-tier descriptions. Current provider terms and account-specific billing controls must be checked directly before any future authorization.

## Conditions for reconsideration

1. Verify current official terms and no-card onboarding without creating an account or supplying payment details.
2. Verify the account cannot silently move to a paid usage model, enable auto-recharge, or accrue metered charges; if this cannot be proven, reject the provider.
3. Restrict any candidate to static files only: no Worker/Function/API execution, database, authentication, forms, analytics, tracking, external secrets, or customer/staff data.
4. Inspect the built artifact and network dependencies before publication; only invented fictional data is allowed.
5. Obtain explicit deployment authorization after all checks. Until then, remain local/offline.

## Result

No host passed all mandatory criteria. No deployment, external account, billing change, card entry, API exposure, or spend occurred. Main remains untouched; this evidence note is intended for develop only.
