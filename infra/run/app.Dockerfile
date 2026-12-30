FROM hs-next-base
ENV AWS_DEFAULT_REGION=us-east-1 AWS_EC2_METADATA_DISABLED=true PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/repo
COPY hs_access_control hs_access_control
COPY hs_s3_auth/api hs_s3_auth/api
COPY hs_s3_proxy/api /app/api
COPY hs_cloudnative_schemas hs_cloudnative_schemas
COPY hs_event_s3 hs_event_s3
COPY hs_extract hs_extract
COPY hs_discover/search_indexes hs_discover/search_indexes
COPY repository_api repository_api
COPY discovery-atlas/frontend/dist /vue
COPY infra/checkpoint/edge.sh infra/checkpoint/router.conf infra/checkpoint/s3-edge.sh infra/run/start.py ./
RUN sed -n '/^  map /p' edge.sh >/tmp/cookies && sed -n '/proxy_set_header Cookie/p;/proxy_set_header X-Goog/p;/proxy_set_header X-Serverless/p' edge.sh >/tmp/filter && sed -i '/^http {/r /tmp/cookies' router.conf && sed -i '/proxy_set_header Authorization/r /tmp/filter' router.conf
RUN sed -i '/proxy_set_header X-Amz-Date/a\      proxy_set_header X-Amz-Checksum-Mode $http_x_amz_checksum_mode;' s3-edge.sh
RUN ln -s /repo/hs_cloudnative_schemas/schema/json_schemas /schemas && sed -i 's/S3_BACKEND/127.0.0.1:9000/g' s3-edge.sh && sed -i 's/listen 8000/listen 8080/;s/keycloak:8080/127.0.0.1:8081/;s/api:8000/127.0.0.1:8000/' router.conf
ENTRYPOINT ["python","start.py"]
