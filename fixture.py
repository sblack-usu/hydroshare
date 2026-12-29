import sys
import rasterio
import numpy as np
from rasterio.transform import from_origin

with rasterio.io.MemoryFile() as m:
    with m.open(
        driver="GTiff",
        width=3,
        height=2,
        count=1,
        dtype="uint8",
        crs="EPSG:4326",
        transform=from_origin(-112, 41, 0.01, 0.01),
    ) as ds:
        ds.write(np.array([[1, 2, 3], [4, 5, 6]], dtype="uint8"), 1)
    sys.stdout.buffer.write(m.read())
