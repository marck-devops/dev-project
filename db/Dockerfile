FROM postgres:16-alpine

# Pick up OS security fixes newer than the base image. The bundled gosu is
# built with an old Go toolchain that Trivy flags; replace it with Alpine's
# su-exec, which takes the same arguments (the entrypoint runs
# "gosu postgres ..." to drop root). The base image's su-exec is only a
# symlink to gosu, so it goes too.
RUN apk upgrade --no-cache \
 && apk add --no-cache su-exec \
 && rm -f /usr/local/bin/gosu /usr/local/bin/su-exec \
 && cp /sbin/su-exec /usr/local/bin/gosu

# Scripts here run in name order, ONLY on first start (empty data volume).
COPY init/ /docker-entrypoint-initdb.d/

EXPOSE 5432
