#!/bin/sh
set -eu
cd "$(dirname "$0")/../../discovery-atlas/frontend"
VITE_APP_NAME=HydroShare VITE_LOCAL_ZONES=1 VITE_APP_BASE=/ VITE_APP_API_URL=/hsapi/discovery-atlas npm run build -- --outDir "${1:-dist-pilot}"
icons="${1:-dist-pilot}/static/static/img"
mkdir -p "$icons"
for icon in orcid.logo.icon.svg researchgate.png researcherID.png google-scholar.svg; do
  cp "../../theme/static/img/$icon" "$icons/"
done
