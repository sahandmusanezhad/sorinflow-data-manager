#!/bin/sh
# nginx does not start when a certificate it names is missing. So the site with
# HTTPS is taken only once both files are there.
set -e

site=http
if [ -f /etc/nginx/ssl/fullchain.pem ] && [ -f /etc/nginx/ssl/privkey.pem ]; then
    site=https
fi

echo "serving over $site"
cp "/etc/nginx/sorinflow/$site.conf" /etc/nginx/conf.d/default.conf
exec nginx -g 'daemon off;'
