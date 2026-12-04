#!/bin/sh
# Hand the data folder to an ordinary user, then run the service as that user (not as root).
set -e
chown -R collector:collector /data
exec setpriv --reuid=collector --regid=collector --init-groups uvicorn app:app --host 0.0.0.0 --port 8000
