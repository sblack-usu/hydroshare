FROM python:3.12-slim
WORKDIR /repo
RUN apt-get update && apt-get install --no-install-recommends -y nginx libexpat1 && rm -rf /var/lib/apt/lists/*
COPY repository_api/requirements.txt /tmp/api.txt
COPY infra/keycloak/requirements.txt /tmp/oidc.txt
RUN pip install --no-cache-dir -r /tmp/api.txt -r /tmp/oidc.txt 'google-cloud-storage>=3,<4' awscrt pyproj rasterio requests 'pydantic[email]>=2,<3'
