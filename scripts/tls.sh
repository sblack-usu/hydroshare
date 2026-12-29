#!/bin/sh
set -eu
umask 077
mkdir -p .lab-tls
if [ ! -s .lab-tls/key.pem ] || [ ! -s .lab-tls/cert.pem ] || ! openssl x509 -checkend 86400 -noout -in .lab-tls/cert.pem >/dev/null; then
cat > .lab-tls/localhost.cnf <<'CONF'
[req]
distinguished_name=subject
x509_extensions=extensions
prompt=no
[subject]
CN=localhost
[extensions]
subjectAltName=IP:127.0.0.1,DNS:localhost
basicConstraints=critical,CA:FALSE
extendedKeyUsage=serverAuth
CONF
openssl req -x509 -newkey rsa:2048 -nodes -config .lab-tls/localhost.cnf -days 14 -keyout .lab-tls/key.pem -out .lab-tls/cert.pem
fi
