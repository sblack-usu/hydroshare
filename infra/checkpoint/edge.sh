cat >/tmp/check.conf <<'NGINX'
worker_processes 1;
pid /tmp/nginx.pid;
error_log /dev/stderr warn;
events { worker_connections 256; }
http {
  access_log off;
  server {
    listen 8080;
    client_max_body_size 24m;
    location / {
      proxy_pass http://BACKEND_IP:8000;
      proxy_set_header Host $http_host;
      proxy_set_header X-Forwarded-Proto https;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header Cookie "";
      proxy_set_header X-Goog-IAP-JWT-Assertion "";
      proxy_set_header X-Serverless-Authorization "";
      proxy_set_header X-Goog-Authenticated-User-Email "";
      proxy_set_header X-Goog-Authenticated-User-ID "";
      proxy_request_buffering off;
      proxy_buffering off;
      proxy_read_timeout 110s;
    }
  }
}
NGINX
exec nginx -c /tmp/check.conf -g 'daemon off;'
