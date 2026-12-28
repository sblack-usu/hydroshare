#!/bin/sh
set -eu
cd "$(dirname "$0")"
dir=$(mktemp -d "$PWD/geo-core.XXXXXX")
trap 'rm -rf "$dir"' EXIT
cp -R node_modules/vue-source/src node_modules/vue-source/package.json node_modules/vue-source/vite.config.ts node_modules/vue-source/tsconfig.json node_modules/vue-source/tsconfig.node.json "$dir/"
ln -s "$PWD/node_modules/vue-source/node_modules" "$dir/node_modules"
cp src/offline-grid.js "$dir/src/"
python3 - "$dir" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])/'src/renderers/layouts/MapLayoutRenderer.vue'
s=p.read_text().replace("import L from 'leaflet';","import L from 'leaflet';\nimport {offlineGrid} from '../../offline-grid.js';")
p.write_text(s[:s.index("      L.tileLayer(")]+"      offlineGrid(L,map);\n"+s[s.index("      map.attributionControl.setPrefix"):])
PY
(cd "$dir" && node_modules/.bin/vite build --mode prod)
VITE_GEO_CORE="$dir/dist" sh batch-search-build.sh
