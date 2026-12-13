# 1.30 is the current stable nginx line (1.27 is end-of-life)
FROM nginx:1.30-alpine

# Pick up OS security fixes newer than the base image
RUN apk upgrade --no-cache \
 && rm /etc/nginx/conf.d/default.conf
COPY nginx.conf /etc/nginx/conf.d/app.conf
COPY html/ /usr/share/nginx/html/

EXPOSE 80

HEALTHCHECK --interval=10s --timeout=3s --retries=3 \
  CMD wget -qO- http://127.0.0.1/ >/dev/null || exit 1
