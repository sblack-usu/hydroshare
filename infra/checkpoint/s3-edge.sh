# Cloud Run terminates TLS. The existing proxy verifies SigV4 and authorizes each request.
cat > /tmp/s3.conf <<'NGINX'
worker_processes 1;
pid /tmp/s3.pid;
error_log /dev/stderr crit;
events {worker_connections 128;}
http {
  access_log off;
  server_tokens off;
  server {
    listen 8080;
    client_max_body_size 10m;
    client_body_buffer_size 128k;
    default_type application/xml;
    error_page 403 = @denied;
    location @denied { return 403 '<Error><Code>AccessDenied</Code></Error>'; }
    location / { return 403; }
    location ~ "^/repo-data(?:/?|/[a-f0-9]{32}/data/contents/.+)$" {
      if ($request_method !~ ^(GET|HEAD|PUT|DELETE)$) { return 403; }
      if ($http_authorization !~ "^AWS4-HMAC-SHA256 Credential=[^/ :,]+:[0-9a-f]{32}:[0-9]{10}/[0-9]{8}/us-east-1/s3/aws4_request, *SignedHeaders=[a-z0-9;-]+, *Signature=[0-9a-f]{64}$") { return 403; }
      if ($http_authorization !~ "SignedHeaders=(?:[a-z0-9-]+;)*host(?:;[a-z0-9-]+)*;x-amz-date(?:;|,)") { return 403; }
      if ($http_x_amz_date !~ "^[0-9]{8}T[0-9]{6}Z$") { return 403; }
      if ($http_x_amz_content_sha256 !~ "^(?:[0-9a-f]{64}|UNSIGNED-PAYLOAD)$") { return 403; }
      if ($http_content_encoding) { return 403; }
      if ($http_x_amz_copy_source) { return 403; }
      if ($http_x_amz_meta_hs_file_id) { return 403; }
      proxy_pass_request_headers off;
      proxy_set_header Host $http_host;
      proxy_set_header Authorization $http_authorization;
      proxy_set_header X-Amz-Date $http_x_amz_date;
      proxy_set_header X-Amz-Content-Sha256 $http_x_amz_content_sha256;
      proxy_set_header If-None-Match $http_if_none_match;
      proxy_set_header If-Match $http_if_match;
      proxy_set_header Content-Type $http_content_type;
      proxy_set_header Content-MD5 $http_content_md5;
      proxy_set_header Range $http_range;
      proxy_set_header If-Range $http_if_range;
      proxy_set_header Accept-Encoding "";
      proxy_http_version 1.1;
      proxy_buffering off;
      proxy_redirect off;
      proxy_intercept_errors on;
      proxy_read_timeout 90s;
      proxy_pass http://S3_BACKEND;
    }
  }
}
NGINX
exec nginx -c /tmp/s3.conf -g 'daemon off;'
