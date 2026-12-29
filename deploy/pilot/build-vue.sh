#!/bin/sh
set -eu
cd "$(dirname "$0")/../../discovery-atlas/frontend"
VITE_APP_NAME=HydroShare VITE_LOCAL_ZONES=1 VITE_APP_BASE=/ VITE_APP_API_URL=/hsapi/discovery-atlas npm run build -- --outDir dist-pilot
