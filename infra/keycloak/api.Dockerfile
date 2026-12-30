FROM python:3.12-slim
WORKDIR /repo
COPY repository_api/requirements.txt .
RUN pip install -r requirements.txt
COPY infra/keycloak/requirements.txt oidc.txt
RUN pip install -r oidc.txt
