# Image of the psymap container: the stock caddy:2-alpine with the site's
# Caddyfile baked in (written with Claude Code, after neurarium/docker/).
#
# Build context: this docker/ folder (docker-compose.yml `context: .`), whose
# .dockerignore lets only the Caddyfile through. The site files are not in
# the image: they are mounted read-only at /srv by docker-compose.yml, so a
# data or page update is a plain rsync with no rebuild.
FROM caddy:2-alpine

# The official image gives the caddy binary the file capability
# cap_net_bind_service=+ep so that a non-root user can bind ports 80/443.
# Here caddy runs as UID 1000 under no-new-privileges with every capability
# dropped (docker-compose.yml), and there that *effective* file capability
# makes execve fail with "exec /usr/bin/caddy: operation not permitted".
# Port 8559 is unprivileged, so the capability is useless: strip it.
# libcap (for setcap) is only installed for this step.
RUN apk add --no-cache --virtual .build-deps libcap \
    && setcap -r /usr/bin/caddy \
    && apk del .build-deps

# Baked rather than bind-mounted: a single-file bind mount keeps pointing at
# the old inode when rsync or an editor replaces the file, so a changed
# Caddyfile would silently not apply. A rebuild (deploy.sh runs
# `docker compose build` then `up -d`) recreates the container only when
# this file changed. The image's default command,
# `caddy run --config /etc/caddy/Caddyfile --adapter caddyfile`, reads it.
COPY Caddyfile /etc/caddy/Caddyfile
