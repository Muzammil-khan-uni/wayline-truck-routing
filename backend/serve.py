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

    host = "0.0.0.0" if settings.ON_RENDER else os.getenv("WAYLINE_BIND", "127.0.0.1")
    port = int(os.getenv("PORT", "10000" if settings.ON_RENDER else "8080"))
    try:
        server = create_server(
            application,
            host=host,
            port=port,
            threads=4,
            url_scheme="https" if settings.ON_RENDER else "http",
            max_request_body_size=settings.DATA_UPLOAD_MAX_MEMORY_SIZE,
            channel_timeout=180,
        )
    except OSError as error:
        raise SystemExit(f"Cannot listen on {host}:{port}. {error}") from error

    address = (
        "https://" + settings.ALLOWED_HOSTS[0] + "/"
        if settings.ON_RENDER
        else f"http://{host}:{server.effective_port}/"
    )
    print(f"Wayline ({settings.MODE}) at {address}  Ctrl+C to stop", flush=True)
    if args.open and host == "127.0.0.1":
        webbrowser.open(address)
    try:
        server.run()
    finally:
        server.close()


if __name__ == "__main__":
    main()
