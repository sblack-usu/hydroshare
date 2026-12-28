"""No credentials or network inputs. Decode only bounded GeoTIFF headers via GDAL."""

import json
import sys
import subprocess
import resource
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "metadata-extractor/hsextract/hs_cn_schemas/schema")
)
from src import dataset, datavariable, base  # noqa: E402 - requires the isolated schema or helper path

resource.setrlimit(resource.RLIMIT_CPU, (6, 7))
resource.setrlimit(resource.RLIMIT_FSIZE, (2097152, 2097152))
raw = sys.stdin.buffer.read(33554433)
if len(raw) > 33554432 or raw[:4] not in (b"II*\0", b"MM\0*", b"II+\0", b"MM\0+"):
    raise ValueError
with open("info", "wb") as out:
    subprocess.run(
        ["/opt/homebrew/bin/gdalinfo", "-json", "-if", "GTiff", "-nomd", "-norat", "-noct", "/vsistdin/"],
        input=raw,
        stdout=out,
        stderr=subprocess.DEVNULL,
        timeout=7,
        check=True,
        env=dict(
            PROJ_NETWORK="OFF",
            GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
            GDAL_PAM_ENABLED="NO",
            GDAL_CACHEMAX="16",
        ),
    )
d = json.loads(Path("info").read_bytes())
width, height = d["size"]
if d["driverShortName"] != "GTiff" or not 1 <= len(d["bands"]) <= 32 or min(width, height) < 1:
    raise ValueError
ring = d["wgs84Extent"]["coordinates"][0]
x, y = zip(*ring)
w, s, e, n = min(x), min(y), max(x), max(y)
if not (-180 <= w < e <= 180 and -90 <= s < n <= 90 and e - w <= 180):
    raise ValueError
dims = [datavariable.Dimension(name=k, shape=v) for k, v in (("columns", width), ("rows", height))]
bands = [
    datavariable.DataVariable(
        name="Band " + str(b["band"]), band=b["band"], dimensions=["columns", "rows"], dataType=b["type"]
    )
    for b in d["bands"]
]
model = dataset.ScientificDataset(
    additionalType=dataset.AdditionalType.GEOGRAPHIC_RASTER,
    variableMeasured=bands,
    dimensions=dims,
    spatialCoverage=base.Place(geo=base.GeoShape(box=f"{s} {w} {n} {e}")),
)
print(model.model_dump_json(by_alias=True, exclude_none=True))
