# Build and serve Wayline

## Run the packaged app locally

From the extracted `wayline` directory, run `py -3.11 start.py` on Windows or `python3.12 start.py` on Linux and macOS. The launcher installs the pinned requirements into the project’s virtual environment. Waitress serves both the React build and Django API at [127.0.0.1:8080](http://127.0.0.1:8080/). WhiteNoise serves only `frontend/dist`. The server binds to the loopback interface. The local demo needs no keys or Node installation.

Use `--env-file "path/to/backend/.env"` to load an existing private configuration without copying it. The server checks the supplied path before starting. Without this option, Django loads the usual `backend/.env`. Environment variables already set by the operating system take precedence. Check [the active configuration](http://127.0.0.1:8080/api/config/) to confirm the mode. If the port is occupied, run `py -3.11 start.py --port 8081` and use that port in both URLs.

## Optional public demo on Render

The included [render.yaml](../render.yaml) describes one Python web service. This option publishes a **public demo** using synthetic forecasts and the bundled relief map. It requests the free service plan, leaves automatic deploys off and generates a Django secret on the host. The repository can stay private. Review the service visibility and plan before creating it.

1. Use the inner `wayline` directory as the repository root. The files `render.yaml`, `start.py` and `README.md` should sit alongside `backend` and `frontend`. Keep the supplied `.gitignore`. Review `git status --short` before committing. Only the two `.env.example` templates belong in version control.
2. When ready to publish, connect that repository using **New → Blueprint** in the [Render dashboard](https://dashboard.render.com/). Check the selected branch and the single web service. Apply the Blueprint when ready. The first deployment builds the app from source.
3. The build installs the Python pins, runs `npm ci` with development tools, compiles React and runs Django checks and backend tests. The host starts `python backend/serve.py`. Waitress uses `PORT`, binds to `0.0.0.0` on the host and accepts the hostname from `RENDER_EXTERNAL_HOSTNAME`. The release settings disable debug output. For a custom domain, add its exact hostname to `DJANGO_ALLOWED_HOSTS`.
4. Open the assigned HTTPS URL and check `/api/config/` for HTTP 200 and `mode=demo`. Confirm three route cards, the Foothills recommendation and a working 0–48 h slider. For a later source update use the dashboard’s manual deploy control.

The health check uses `/api/config/` and spends no provider quota. Keep live API keys out of the Blueprint and browser variables. A public live service can consume the account’s routing and weather allowance. Before enabling it, set appropriate access and quota controls, supply the server-side credentials through the host, and change the Blueprint mode to `live`. Never commit a local settings file.

References include Render’s [Blueprint fields](https://render.com/docs/blueprint-spec), [setup guide](https://render.com/docs/infrastructure-as-code), [runtime tools](https://render.com/docs/native-runtimes), [host variables](https://render.com/docs/environment-variables) and [health checks](https://render.com/docs/health-checks).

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
4. Remove or revoke the routing key in a test environment and resubmit. The API returns an actionable credential error. Restore the key or switch that environment to demo.

The verification covers local development, the single-server release and a local run of the Blueprint build command. Public hosting, DNS and TLS remain unverified.
