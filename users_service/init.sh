#!/bin/sh
set -eu

until python -c 'import socket; s=socket.socket(); s.connect(("postgres",5432))'; do
    echo 'Esperando postgres...';
    sleep 2;
done;
until python -c 'import socket; s=socket.socket(); s.connect(("redis",6379))'; do
    echo 'Esperando redis...';
    sleep 2;
done;
until python -c 'import socket; s=socket.socket(); s.connect(("rabbitmq",5672))'; do
    echo 'Esperando rabbitmq...';
    sleep 2;
done;
python manage.py migrate --noinput;
python manage.py init_users;
python manage.py sync_smartcard_permissions;
python manage.py runserver 0.0.0.0:8000 &
celery -A users_service worker --pool=solo --concurrency=1 --loglevel=info