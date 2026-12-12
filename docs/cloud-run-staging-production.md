# Cloud Run staging + production promotion

Owner decision: keep Cloud Run hosting, with **separate staging services**. A push to `main` never deploys to production.

| Lane | Trigger | Cloud Run services | Images |
|---|---|---|---|
| Staging | Push to `main` (path-filtered) or `workflow_dispatch` on **Deploy staging to Cloud Run** | `forerouteweb-staging`, `forerouteweb-model-staging` | Build + push, then deploy by digest |
| Production | `workflow_dispatch` on **Promote production (Cloud Run)** only | `forerouteweb`, `forerouteweb-model` (existing) | **No rebuild** — deploy already-staged digests |

`ios/**`-only changes do not trigger the staging deploy workflow (path filter). CI runs Swift contract round-trip in Docker (`swift:5.10-jammy`); the xcodebuild job is intentionally skipped until a macOS runner is approved.

Both workflows run the image-content check so `ml/data/new_england` stays out of images.

## Difficulty mock env flag

Staging web sets `DIFFICULTY_MOCK_ENABLED=true` so `POST /api/difficulty` and `/difficulty-mock` are available for QA.

Production promote sets `DIFFICULTY_MOCK_ENABLED=false` explicitly. When the flag is off, the mock API returns 404 and the mock page calls `notFound()`. `/difficulty-mock` is `force-dynamic` so a production image built without the flag still serves the page when staging enables it at runtime.

## GitHub Environment settings (owner)

Create a GitHub Environment named **`production`** on this repository:

1. Repo → Settings → Environments → New environment → name: `production`.
2. **Required reviewers:** add the owner (or the people who may promote). Leave deployment branches unrestricted or limit to `main` as preferred.
3. **Environment secrets** (if you scope secrets to the environment; otherwise repo secrets are fine):
   - `GCP_WORKLOAD_IDENTITY_PROVIDER` — WIF provider resource name (`projects/<project-number>/locations/global/workloadIdentityPools/<pool>/providers/<provider>`).
   - `GCP_SERVICE_ACCOUNT` — deploy service account email (`<name>@<project-id>.iam.gserviceaccount.com`).
   - `NEXT_PUBLIC_MAPBOX_TOKEN` — Mapbox token used at runtime (`<api-key>` placeholder until set).
   - `OPENWEATHER_API_KEY` — OpenWeather key (`<api-key>` placeholder until set).
4. Do **not** put production promotion on push. Only `workflow_dispatch` with `confirm=promote` and digest URIs.

Repo-level secrets used by the staging workflow (same names as today; do not rename):

- `GCP_WORKLOAD_IDENTITY_PROVIDER`
- `GCP_SERVICE_ACCOUNT`
- `NEXT_PUBLIC_MAPBOX_TOKEN`
- `OPENWEATHER_API_KEY`

**Auth note:** `google-github-actions/auth` currently fails with `invalid_target` on this repo. Secret **names** and workflow inputs are unchanged; the owner fixes the WIF provider / service-account binding after this merges.

## GCP permissions (owner)

Same project/region as today (`PROJECT_ID` / `REGION` in the workflows). The deploy service account needs at least:

- Artifact Registry: push/pull on repository `forerouteweb` (e.g. `roles/artifactregistry.writer` on that repo).
- Cloud Run admin on staging **and** production services (e.g. `roles/run.admin`), including creating `forerouteweb-staging` and `forerouteweb-model-staging` if they do not exist yet.
- Service account user on the Cloud Run runtime SA if your project requires it (`roles/iam.serviceAccountUser`).
- Workload Identity User binding from the GitHub WIF principal to `GCP_SERVICE_ACCOUNT` (fix `invalid_target` here).

Placeholders only — no real key material in this repo:

```text
GCP_WORKLOAD_IDENTITY_PROVIDER=projects/<project-number>/locations/global/workloadIdentityPools/<pool>/providers/<provider>
GCP_SERVICE_ACCOUNT=<deploy-sa>@<project-id>.iam.gserviceaccount.com
NEXT_PUBLIC_MAPBOX_TOKEN=<api-key>
OPENWEATHER_API_KEY=<api-key>
```

## How to promote

1. After a green staging deploy, open the workflow run summary and copy the **web** and **model** digest URIs (`…@sha256:…`).
2. Actions → **Promote production (Cloud Run)** → Run workflow.
3. Paste both digests, set `confirm` to `promote`, and wait for the `production` environment approval.
4. After auth, the job verifies those digests match the images currently deployed on `forerouteweb-staging` and `forerouteweb-model-staging`, then deploys them to production without rebuilding.
