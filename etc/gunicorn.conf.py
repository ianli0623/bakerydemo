import os

# Containers and Heroku supply PORT. A direct invocation stays on loopback.
port = os.environ.get("PORT")
bind = os.environ.get("GUNICORN_BIND") or (
    f"0.0.0.0:{int(port)}" if port else "127.0.0.1:8000"
)
wsgi_app = "bakerydemo.wsgi:application"
workers = int(os.environ.get("WEB_CONCURRENCY", "2"))
worker_class = "gthread"
threads = int(os.environ.get("GUNICORN_THREADS", "4"))
preload_app = False
timeout = 60
graceful_timeout = 30
keepalive = 5
# systemd uses signals; do not create a shared per-user control socket.
control_socket_disable = True

# Only the local reverse proxy may supply scheme / forwarding metadata.
forwarded_allow_ips = os.environ.get("FORWARDED_ALLOW_IPS", "127.0.0.1,::1")
secure_scheme_headers = {"X-FORWARDED-PROTO": "https"}
forwarder_headers = ""

accesslog = "-"
errorlog = "-"
capture_output = True
