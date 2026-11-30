#!/bin/sh
set -eu
python manage.py migrate --noinput
python manage.py seed_demo
python manage.py collectstatic --noinput --verbosity 0
exec gunicorn --bind 0.0.0.0:8000 --workers 2 --threads 3 --access-logfile - config.wsgi:application
