"""Run React and Django under a single HTTP origin."""

import argparse
import os
import webbrowser

from waitress import create_server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--open", action="store_true", help="Open the local planner")
    args = parser.parse_args()
    os.environ["DJANGO_SETTINGS_MODULE"] = "config.release"
    from config.wsgi import application
    from django.conf import settings

    host = "0.0.0.0" if settings.HOSTED else os.getenv("WAYLINE_BIND", "127.0.0.1")
    port = int(os.getenv("PORT", "10000" if settings.HOSTED else "8080"))
    try:
        server = create_server(
            application,
            host=host,
            port=port,
            threads=4,
            url_scheme="https" if settings.HOSTED else "http",
            max_request_body_size=settings.DATA_UPLOAD_MAX_MEMORY_SIZE,
            channel_timeout=180,
        )
    except OSError as error:
        raise SystemExit(f"Cannot listen on {host}:{port}. {error}") from error

    address = f"http://{host}:{server.effective_port}/"
    if settings.HOSTED:
        public_host = os.getenv("RAILWAY_PUBLIC_DOMAIN") or os.getenv("RENDER_EXTERNAL_HOSTNAME")
        address = f"https://{public_host}/" if public_host else f"port {server.effective_port}"
    print(f"Wayline ({settings.MODE}) at {address}  Ctrl+C to stop", flush=True)
    if args.open and host == "127.0.0.1":
        webbrowser.open(address)
    try:
        server.run()
    finally:
        server.close()


if __name__ == "__main__":
    main()
