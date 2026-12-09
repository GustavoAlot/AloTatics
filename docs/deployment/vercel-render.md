# Free portfolio deployment: Vercel Hobby + Render Free

This deploys only the recorded read-only portfolio. It does not deploy the private
development database, Riot/Gemini keys, live generation, reference worker or Lab.
Use the repository owner's **correct GitHub account** in VS Code and the hosts.
The remote selected by the owner is `GustavoAlot/AloTatics`; keep its spelling.

## Current delivery status

The source commits are on `main`, and
[GitHub Actions passed](https://github.com/GustavoAlot/AloTatics/actions/runs/48351352953)
for implementation/documentation head `40ae231`. The [data Release](https://github.com/GustavoAlot/AloTatics/releases/tag/portfolio-data-v1)
has both verified assets. The owner made the repository public after the initial
private-asset HTTP 404; anonymous download and clean installation now pass.

The actual public origins are:

- API: `https://alotactics-portfolio-api.onrender.com`.
- Frontend: `https://alo-tatics-bay.vercel.app`.

After the owner's `WEB_ORIGIN` update, the combined GET-only verifier passed on
both origins. See [actual results and limits](../verification/free-deployment-preparation-20261209.md).
The steps below remain the reproducible operator runbook; completed resources do
not need to be created again. Manual browser QA remains separate.

## Prepared public asset

The reviewed archive is `.artifacts/deploy/alotactics-portfolio-v1.zip`, with the
checksum file beside it. It contains exactly `portfolio.json`, `manifest.json` and
`reference.sqlite`, approximately 31.2 MB compressed / 269 MiB reference expanded.
It is excluded from source Git history. The pinned SHA-256 is:

```text
db1e92dd586b5dea32459cc7499262a3fe3e43d8f02cc03ad29096a546acd1e8
```

The snapshot contains the actual historical 556-game reference, 69 selected-profile
matches, two conversation excerpts/seven saved answers and the last valid Insight.
It is not a newly collected sample or a freshly generated analysis. See the
[recorded verification](../verification/portfolio-preview-20261209.md).

## 1. Publish source from VS Code

Commit responsibilities are separated into data/statistics, grounded AI/RAG,
player UI, recorded portfolio, deployment and documentation. Local `.env`, private
DBs/backups and the data archive must stay ignored. No force push is required.

In the repository's VS Code terminal, verify the account and remote, then push:

```powershell
git remote -v
git branch --show-current
git push -u origin main
```

The expected remote is `https://github.com/GustavoAlot/AloTatics.git`, branch `main`.
Authenticate with the correct account if Git/VS Code prompts. Signing into a
different ChatGPT GitHub integration does not change the local Git credential.

## 2. Upload the public data release

On the repository's GitHub Releases page, create tag **`portfolio-data-v1`** from
the reviewed `main` and attach **both** prepared `.zip` and `.zip.sha256` files.
Publish the release. Its repository/asset must be publicly downloadable because
the build intentionally uses no GitHub token. The configured URL is:

```text
https://github.com/GustavoAlot/AloTatics/releases/download/portfolio-data-v1/alotactics-portfolio-v1.zip
```

The Release is uploaded and anonymously accessible at this destination. The public
asset repository must remain accessible for future credential-free builds.
Do not replace an immutable release asset with different bytes. New data needs a
new export/archive/tag/checksum and a reviewed configuration update.

## 3. Create the Render API

Choose a **Hobby workspace** and **Free web service**, import this repository as a
Blueprint using `render.yaml`. It declares exactly one Python service, no paid
disk/database, no worker and no second Node service. Automatic deploys are off.

For a new deployment, open the [Render Blueprint import](https://render.com/deploy?repo=https%3A%2F%2Fgithub.com%2FGustavoAlot%2FAloTatics).
Review the declared Free service before approving creation in the owner's account.

The blueprint pins the public archive URL/checksum. Its build installs locked
dependencies and downloads/verifies/installs the snapshot. Startup only reads the
installed immutable files; it never downloads data, migrates a DB or calls a
provider. Build-installed data is part of the deploy artifact; runtime writes are
not relied upon for persistence.

`WEB_ORIGIN` starts empty, denying browser cross-origin reads until the real Vercel
origin is known. The API can still pass `/health/ready` while configuring the site.
Copy the **actual** HTTPS `onrender.com` URL from Render, not a guessed hostname.

## 4. Create the Vercel frontend

Use **Hobby**, import the same repository and select **Root Directory `apps/web`**.
Keep “Include source files outside of the Root Directory in the Build Step”
enabled so the workspace lock and build script are available. Choose Node 24.x.
`apps/web/vercel.json` specifies the framework and install/build commands.

Set the public environment variable **`NEXT_PUBLIC_API_URL`** to the actual HTTPS
Render origin, without a path or credentials. Do not set Riot/Gemini secrets.
The explicit `build:portfolio` script validates that origin and compiles the public
mode flag into the client. Changes to this address require a new frontend build.

Set the variable for **Production** and **Preview** in Vercel's project settings,
save and redeploy. A local ignored environment file is not uploaded to Vercel.
The first hosted build failed because the variable was absent; Node 26 was also
selected by default, so explicitly choose the supported Node 24 version.

Copy the actual production Vercel origin, put it into Render **`WEB_ORIGIN`**, and
deploy that configuration change. Exact additional origins, if genuinely needed,
can be separated with commas; never use `*` or wildcard preview domains.

The current service was configured through Render's dashboard. The reusable
Blueprint intentionally still declares an empty `WEB_ORIGIN`; a future Blueprint
sync can overwrite a dashboard-only value. Review that value when syncing, or
update the reviewed deployment configuration with the intended origin first.

## 5. Verify before sharing

```powershell
.\.venv\Scripts\python.exe scripts/verify_portfolio_deployment.py --api https://alotactics-portfolio-api.onrender.com --web https://alo-tatics-bay.vercel.app
```

The command uses only GETs: public readiness/mode, exact CORS, no advertised write
routes, absent private routes, saved examples/Insight, reference stats, dashboard
and the five public pages. Review the actual browser on desktop/mobile separately.

Render may sleep after 15 idle minutes and take about one minute to wake. The
frontend has a 90-second bounded readiness stage with a visible explanation,
abort support and manual retry. It does not retry generation or sync calls. A
wrong/private API fails before player lookup.

## Cost and release limits

Stay on Hobby/Free, use the supplied domains, do not add paid databases/disks,
background workers, upgrades or provider credentials. Render without a payment
method suspends services/builds at specified free usage ceilings instead of
charging overages; account eligibility/card verification is controlled by Render.
Do not accept a paid upgrade or add billing to bypass a gate.

Riot registration/policy review, owner approval of published texts and actual
hosted operation are separate from local tests. No source configuration proves
those external gates completed.

Official contracts checked for this preparation:
[Vercel monorepos](https://vercel.com/docs/monorepos),
[Vercel build configuration](https://vercel.com/docs/project-configuration/vercel-json),
[Render Blueprint](https://render.com/docs/blueprint-spec),
[Render Free](https://render.com/docs/free),
[GitHub Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases).
