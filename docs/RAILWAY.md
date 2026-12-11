# Host the live assessment on Railway

The root Dockerfile builds the React client and runs the Django API with Waitress under one HTTPS origin. It defaults to live mode. The local demo and existing Render Blueprint are still available.

1. Open the [Railway dashboard](https://railway.com/dashboard). Select **New Project**, choose your GitHub repository and grant access to this repository. Use the no-card Free plan or trial. The trial account's network access and the remaining usage allowance matter for live calls.
2. If offered, choose **Add Variables** before deploying. In the service’s **Variables** tab add `TOMTOM_KEY` (a key enabled for routing), `DJANGO_SECRET_KEY` (a random value of 32 or more characters), and `WAYLINE_ACCESS_PASSWORD` (a different password of 16 or more characters). Keep the secrets out of Git and recordings. The login username is `wayline`. For an existing paid weather subscription you can optionally add its `OPEN_METEO_KEY`. For a noncommercial assessment with the public weather endpoint, leave it unset.
3. Select the repository root on branch `main`. Railway detects the root Dockerfile. Leave the build and start overrides empty. Under **Settings → Deploy**, set the healthcheck path to `/healthz/`. Deploy the staged changes. Build tests run with synthetic data and temporary credentials. If an automatic first run started before the secrets were set, redeploy after saving them.
4. Under **Settings → Networking → Public Networking**, choose **Generate Domain**. If a target port is requested, use `8080` unless you explicitly changed `PORT`. The app reads the assigned port, the public service hostname, and Railway’s health-check hostname. **Redeploy once after generating the domain** to load the hostname into Django. Do not set `RENDER`, `DJANGO_ALLOWED_HOSTS=*` or a public `VITE_` secret.
5. Open the generated HTTPS address in a private window. First check `/healthz/` for `{"status":"ok"}`. Then sign in at the root and check that the planner shows **Live providers**. Submit Denver, Colorado to Cheyenne, Wyoming, two hours ahead in America/Denver, 36,000 lb and 25-mile checkpoints. Verify returned routes, checkpoint wind/rain/snow, visible basemap and 0–48 h slider. Three alternatives are requested. Current data may yield fewer. Health succeeds even if upstream providers are unreachable.
6. Keep the service and GitHub repository accessible through review. Give the reviewers only the dedicated app credentials through the employer's private form. Confirm the source and Loom links from a fresh browser session. Avoid promising a particular weather result.

## Troubleshooting

| Symptom | What to check |
|---|---|
| Build starts using Railpack | Confirm the latest commit contains `Dockerfile` at the repository root and the service is linked to that branch and root. |
| Missing key at startup | Set all three variables on the web service, deploy the staged changes, and read the first startup error. |
| Public URL returns 400 | Verify the exact hostname in Networking and redeploy after domain creation. Leave `DJANGO_ALLOWED_HOSTS` unset. |
| 401 before logging in | Sign in as `wayline` with the app review password. A private window can clear cached credentials. |
| Bad gateway or failed health check | Confirm target port, the process startup logs and the healthcheck path. The target port and `PORT` must match. |
| UI works but providers fail | Check account verification, outbound HTTPS access, TomTom routing credentials, rate/usage limits, provider status and a future departure. Limited trials can restrict outbound requests. |
| Service paused | Check remaining trial time and included usage. Confirm the service is on the Free plan and redeploy if the trial ended. Avoid paid upgrades unless intended. |

See [Free plan and trials](https://docs.railway.com/pricing/free-plan), [Dockerfile builds](https://docs.railway.com/guides/dockerfiles), [healthchecks](https://docs.railway.com/guides/healthchecks), and [public networking](https://docs.railway.com/guides/public-networking).
