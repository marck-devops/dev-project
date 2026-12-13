# 1.30 is the current stable nginx line (1.27 is end-of-life)
FROM nginx:1.30-alpine

# Pick up OS security fixes newer than the base image, and let nginx run as
# the unprivileged "nginx" user: no "user" directive, pid file in /tmp, and
# a cache dir it can write to.
RUN apk upgrade --no-cache \
 && rm /etc/nginx/conf.d/default.conf \
 && sed -i -e '/^user /d' -e 's#^pid .*#pid /tmp/nginx.pid;#' /etc/nginx/nginx.conf \
 && chown -R nginx:nginx /var/cache/nginx
COPY nginx.conf /etc/nginx/conf.d/app.conf
COPY html/ /usr/share/nginx/html/

# Non-root, so it listens on 8080 rather than 80
USER nginx

EXPOSE 8080

HEALTHCHECK --interval=10s --timeout=3s --retries=3 \
  CMD wget -qO- http://127.0.0.1:8080/ >/dev/null || exit 1
