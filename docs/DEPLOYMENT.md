# Build and serve Wayline

## Run the packaged app locally

From the extracted `wayline` directory, run `py -3.11 start.py` on Windows or `python3.12 start.py` on Linux and macOS. The launcher installs the pinned requirements into the project’s virtual environment. Waitress serves both the React build and Django API at [127.0.0.1:8080](http://127.0.0.1:8080/). WhiteNoise serves only `frontend/dist`. The server binds to the loopback interface. The local demo needs no keys or Node installation.

Use `--env-file "path/to/backend/.env"` to load an existing private configuration without copying it. The server checks the supplied path before starting. Without this option, Django loads the usual `backend/.env`. Environment variables already set by the operating system take precedence. Check [the active configuration](http://127.0.0.1:8080/api/config/) to confirm the mode. If the port is occupied, run `py -3.11 start.py --port 8081` and use that port in both URLs.

## Render Free with live providers

This package targets a single password-protected assessment service. The plan can sleep after 15 idle minutes. The first request can take about a minute. Review account limits and external provider quotas before sharing the URL. Use always-on capacity and a shared rate-limit store for sustained production traffic.

### 1. Prepare the repository

Use the supplied Windows helper in the download, or push the inner project directory to an empty GitHub repository. Grant the reviewer access if you keep the repository private. At the top level of the main branch you should see `render.yaml`, `deploy/build.sh`, `backend/` and `frontend/`. Keep your local `.env` and virtual environment on your computer. The two example files have empty credentials. The deployment builds the frontend from source.

### 2. Create the service

1. Sign in at [Render](https://dashboard.render.com/). Choose **New → Blueprint**. Authorize GitHub access to this repository and click **Connect**.
2. Name the Blueprint `wayline`. Choose branch `main` and path `render.yaml`. Leave the root directory at the repository root.
3. Review **one Free web service** named `wayline-planner`. No database or separate static site is required.
4. Fill both prompted values in Render. Use a TomTom key enabled for routing for `TOMTOM_KEY` and a separate, random password of at least 16 characters for `WAYLINE_ACCESS_PASSWORD`. Use plain values without surrounding quotes. Save the password securely. Never send the provider key to reviewers.
5. Click **Deploy Blueprint** and open the web service. Follow the build and runtime logs until its status becomes **Live**.

The Blueprint generates `DJANGO_SECRET_KEY`, disables debug mode, sets `WAYLINE_MODE=live` and uses `PORT` and `RENDER_EXTERNAL_HOSTNAME` from the host. The build runs `bash deploy/build.sh` and the server starts with `python backend/serve.py`. WhiteNoise serves the compiled React assets. Waitress treats requests as HTTPS behind Render’s TLS proxy. Django accepts the Render hostname and any explicitly configured exact custom domains. Keep the default same-origin `/api` path.

### 3. Verify the service

1. Open the service's own **https://…onrender.com** link. Append `/healthz/` to see `{"status":"ok"}`. This checks application availability only.
2. Visit the root URL. The browser asks for username **wayline** and the password you chose. The API also requires these credentials. Open `/api/config/` after signing in and look for `"mode":"live"`.
3. On the planner, select Denver, Colorado and Cheyenne, Wyoming from the suggestions. Set departure two hours ahead in America/Denver, 36,000 lb and 25 mi. Click **Analyze routes**. Confirm a basemap, returned routes, checkpoints and weather details. A provider can return fewer than three alternatives.
4. Move the forecast slider through +12 and +48 h and expand a checkpoint. Coverage and recommendations depend on current provider results. Do not compare today’s weather with the recorded Windows example.

### Recovery

| Symptom | Action |
|---|---|
| GitHub repository missing | Grant Render access to this repository in GitHub, then refresh the repository picker. |
| Missing Blueprint or build script | Check the repository root and selected branch. An uploaded ZIP alone cannot build. |
| Build fails at settings validation | Check the two secret values, including password length. The host must supply the generated Django key. Review the first error in Logs. |
| HTTP 401 | Sign in with the username wayline and your reviewer password. Use a private window to discard a previous browser login. |
| Health succeeds but routing fails | Check credential permissions, API quota, future local departure and provider availability. A health check makes no external API calls. |
| HTTP 429 or incomplete weather | Allow time for the limit to reset. Check the routing and weather providers' account allowances. |
| Wrong key or exposed password | Rotate only the affected value at its source. In the service's Environment page update it, then use **Save and deploy**. |

Source pushes are set to manual deployment. For a code update, use the service’s **Manual Deploy** control. Blueprint configuration changes can sync independently. For live mode on a paid weather plan, set `OPEN_METEO_KEY` privately in Render. The default Open-Meteo configuration uses public endpoints subject to their terms. The app does not validate truck dimensions or clearances.

The HTTPS policy applies for one hour to the service hostname only. Django's deployment audit reports W005 and W021 because the package leaves subdomains and browser preload outside this policy. The server limits requests to 16 KiB. Caches and API throttles live inside a single process. Requests sharing a proxy address may share a rate limit.

Official reference pages cover [Blueprint creation](https://render.com/docs/infrastructure-as-code), [environment values](https://render.com/docs/configure-environment-variables), [TLS](https://render.com/docs/tls), [Free plan limits](https://render.com/docs/free) and [health checks](https://render.com/docs/health-checks).

## Local and release builds

Use Python 3.11 or 3.12 with the pinned backend requirements, Node 22.12+ or 24, and the npm lockfile. From the project directory:

```powershell
Set-Location frontend
npm.cmd ci
npm.cmd run build
npm.cmd run preview -- --host 127.0.0.1
```

The release bundle is in `frontend/dist/` with hashed JS/CSS/fonts and a local relief image. Vite preview serves it on port 4173 and forwards `/api` to port 8000. Start Django separately as in the README. Vite's development and preview servers are for local use.

## Serve Django behind a reverse proxy

Install the backend requirements in a virtual environment. Set a random `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=false`, `DJANGO_ALLOWED_HOSTS=planner.example.com`, and use the intended provider mode. For a local deployment smoke test include `localhost,127.0.0.1` in allowed hosts. The application uses the Django WSGI entry point. Waitress is included and runs on Windows or Linux.

```powershell
Set-Location backend
..\.venv\Scripts\waitress-serve.exe --listen=127.0.0.1:8000 --threads=4 config.wsgi:application
```

On Linux use `../.venv/bin/waitress-serve --listen=127.0.0.1:8000 --threads=4 config.wsgi:application`. Keep the process running with your service manager. Serve the built frontend and the API under one HTTPS origin. An Nginx server block can use the following locations after TLS and the domain are configured:

```nginx
root /srv/wayline/frontend/dist;
location /api/ {
    client_max_body_size 16k;
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $remote_addr;
    proxy_read_timeout 180s;
}
location /assets/ {
    try_files $uri =404;
    add_header Cache-Control "public, max-age=31536000, immutable";
}
location / {
    try_files $uri $uri/ /index.html;
}
```

Keep server secrets outside frontend build variables. `VITE_API_BASE` defaults to `/api`. Django emits no cross-origin permissions. If using different hosting services, reverse-proxy the API under the frontend hostname. Avoid caching POST analyses at the edge. Use a shared Django cache and a deployment-wide provider budget before scaling to multiple workers, since the supplied throttles and forecast cache are process-local. Size your worker count against upstream concurrency and the account quotas. Configure proxy access logs to avoid retaining geocoding query strings if location privacy is required.

## Smoke checks

1. Request `GET /api/config/` and check the returned mode. Open the planner in a browser and run the README fixture. Resize to a phone width, select Interstate and inspect mile 50.
2. Verify that visible risk cells change with the slider. Browser network tools should show zero new requests for frames 0–48. Verify the map position, selected route and recommendation stay fixed.
3. For live mode, use `python manage.py smoke_live --providers-only` in the backend environment. With a valid TomTom key, run `python manage.py smoke_live`. Review route count and eligibility, then repeat the trip in the browser. Confirm the live profile, OpenStreetMap tiles, attribution, projected arrival and missing weather behavior.
4. Run `python tests/hosting_checks.py` after building to verify the Render access rules with test credentials. A Render release in live mode checks for missing secrets before startup.

The verification covers local development, the single-server release and a local run of the Blueprint build command. Public hosting, DNS and TLS remain unverified.
