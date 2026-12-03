#!/bin/bash
set -euo pipefail

: "${ODOO_MASTER_PASSWORD:?Configure ODOO_MASTER_PASSWORD in .env}"
: "${ODOO_DB_NAME:?Configure ODOO_DB_NAME in .env}"

umask 077
printf '[options]\nadmin_passwd = %s\ndata_dir = /var/lib/odoo\n' "$ODOO_MASTER_PASSWORD" > /tmp/restaurant-odoo.conf
export ODOO_RC=/tmp/restaurant-odoo.conf

exec /entrypoint.sh -- server \
    --db-filter="^${ODOO_DB_NAME}$" \
    --no-database-list \
    --http-interface=0.0.0.0 \
    --addons-path=/usr/lib/python3/dist-packages/odoo/addons,/mnt/extra-addons \
    "$@"
