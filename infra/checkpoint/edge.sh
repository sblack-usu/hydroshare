cat >/tmp/check.conf <<'NGINX'
worker_processes 1;
pid /tmp/nginx.pid;
error_log /dev/stderr warn;
events { worker_connections 256; }
http {
  access_log off;
  map $cookie_river_flow $hs0 { "" ""; default "river_flow=$cookie_river_flow; "; }
  map $cookie_river_session $hs1 { "" ""; default "river_session=$cookie_river_session; "; }
  map $cookie_auth_session_id $hs2 { "" ""; default "AUTH_SESSION_ID=$cookie_auth_session_id; "; }
  map $cookie_kc_restart $hs3 { "" ""; default "KC_RESTART=$cookie_kc_restart; "; }
  map $cookie_keycloak_identity $hs4 { "" ""; default "KEYCLOAK_IDENTITY=$cookie_keycloak_identity; "; }
  map $cookie_keycloak_session $hs5 { "" ""; default "KEYCLOAK_SESSION=$cookie_keycloak_session; "; }
  map $cookie_kc_auth_session_hash $hs6 { "" ""; default "KC_AUTH_SESSION_HASH=$cookie_kc_auth_session_hash; "; }
  map $cookie_keycloak_remember_me $hs7 { "" ""; default "KEYCLOAK_REMEMBER_ME=$cookie_keycloak_remember_me; "; }
  map $cookie_kc_state_checker $hs8 { "" ""; default "KC_STATE_CHECKER=$cookie_kc_state_checker; "; }
  server {
    listen 8080;
    client_max_body_size 24m;
    location / {
      proxy_pass http://BACKEND_IP:8000;
      proxy_set_header Host $http_host;
      proxy_set_header X-Forwarded-Proto https;
      proxy_set_header X-Forwarded-For $remote_addr;
      proxy_set_header Cookie "$hs0$hs1$hs2$hs3$hs4$hs5$hs6$hs7$hs8";
      proxy_buffer_size 32k;
      proxy_buffers 8 32k;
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
