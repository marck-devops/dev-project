FROM postgres:16-alpine

# Scripts here run in name order, ONLY on first start (empty data volume).
COPY init/ /docker-entrypoint-initdb.d/

EXPOSE 5432
