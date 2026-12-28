#!/bin/sh
set -eu
cd "$(dirname "$0")"
VITE_PILOT_HOME=1 VITE_PILOT_FILES=1 VITE_LOCAL_EDITOR=1 VITE_BETA_PREVIEW=1 VITE_APP_API_URL=/hsapi/discovery-atlas VITE_APP_ORIGIN=http://127.0.0.1:18762 VITE_FULL_DEMO=1 VITE_PILOT=0 VITE_APP_BASE=/ VITE_APP_S3_PROXY_URL=http://127.0.0.1:18762 npm run build -- --outDir dist-file-details
