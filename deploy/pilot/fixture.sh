#!/bin/sh
set -eu
docker compose exec -T worker python - <<'PY' > .local/logan.tif
import sys
import numpy as np
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
with MemoryFile() as f:
    with f.open(driver="GTiff", width=110, height=230, count=1, dtype="float32",
                crs="EPSG:26912", transform=from_origin(430000, 4610000, 30, 30)) as dst:
        dst.write(np.arange(25300, dtype="float32").reshape(230,110),1)
    sys.stdout.buffer.write(f.read())
PY
