#!/bin/sh
set -e

case "${DATABASE_URL:-}" in
    postgres://*|postgresql://*)
        until psql "$DATABASE_URL" -c '\q'; do
            >&2 echo "Postgres is unavailable - sleeping"
            sleep 1
        done
        >&2 echo "Postgres is up - continuing"
        ;;
esac

case "${1##*/}" in
    gunicorn)
        /venv/bin/python manage.py migrate --noinput
        ;;
esac

if [ "x$DJANGO_LOAD_INITIAL_DATA" = 'xon' ]; then
	/venv/bin/python manage.py load_initial_data
fi

exec "$@"
