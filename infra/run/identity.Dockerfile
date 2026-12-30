FROM python:3.12-slim AS config
WORKDIR /src
COPY infra/keycloak/realm.json infra/keycloak/realm.json
COPY infra/checkpoint/realm.py .
RUN CHECKPOINT_ORIGIN=https://placeholder.invalid python realm.py | sed 's|https://placeholder.invalid|${APP_ORIGIN}|g;s|http://auth:8001|http://127.0.0.1:8001|g' >/realm.json
FROM hs-next-provider
COPY --from=config /realm.json /opt/keycloak/data/import/river-realm.json
CMD ["start","--http-enabled=true","--http-port=8081","--http-relative-path=/auth","--import-realm","--proxy-headers=xforwarded","--cache=local","--db=postgres"]
