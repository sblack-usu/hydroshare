from pyproj import CRS
from pydantic import ValidationError
from hs_cloudnative_schemas.schema.base import GeoShape, SpatialReference, Place
from hs_cloudnative_schemas.schema.dataset import ScientificDataset, AdditionalType
from hs_cloudnative_schemas.schema.datavariable import DataVariable, Dimension


def encode_raster_dataset(src, multiband=False, validate_bbox=True):
    """Encode an open raster dataset. The caller owns the reader lifetime."""
    # Cell Information
    cell_columns = src.width
    cell_rows = src.height
    # cell_data_type = src.dtypes[0]
    # cell_x_size = src.transform.a
    # cell_y_size = abs(src.transform.e)

    # Build dataset dimensions.
    dimensions = [
        Dimension(name="columns", shape=cell_columns),
        Dimension(name="rows", shape=cell_rows),
    ]

    if multiband:
        dimensions.insert(0, Dimension(name="band", shape=src.count))

    # Bands
    num_bands = src.count
    band_data = {}
    for band in range(1, num_bands + 1):
        dat = src.read(band)
        dims = ["columns", "rows"] if not multiband else ["band", "columns", "rows"]
        band_meta = dict(
            min_value=dat.min().item(),
            max_value=dat.max().item(),
            nan_value=src.nodatavals[band - 1],
            dtype=str(dat.dtype),
            dims=dims,
        )
        band_data[band] = band_meta

    # Extent
    extent_west, extent_south, extent_east, extent_north = src.bounds

    # Other metadata
    # name = src.name.split('/')[1:][0]

    crs = CRS.from_wkt(src.crs.wkt)
    # Encode metadata
    box_str = f"{extent_south} {extent_west} {extent_north} {extent_east}"
    # Bbox validation expects geographic lat/lon degrees. For projected CRS values
    # (e.g., meters), strict validation will fail even when metadata is valid.
    should_validate_bbox = validate_bbox and (crs is None or crs.is_geographic)
    try:
        geo = GeoShape(box=box_str, validate_bbox=should_validate_bbox)
    except ValidationError:
        geo = GeoShape(box=box_str, validate_bbox=False)

    srs = SpatialReference(
        name=crs.name,
        srsType=crs.type_name.split(" ")[0],
        code=crs.to_string(),
        wktString=crs.to_wkt(),
    )

    place = Place(geo=geo, srs=srs)

    gridvariables = []
    for band_idx in band_data.keys():
        variables = DataVariable(
            name=f"Band {band_idx}",
            dataType=band_data[band_idx]["dtype"],
            minValue=band_data[band_idx]["min_value"],
            maxValue=band_data[band_idx]["max_value"],
            noDataValue=band_data[band_idx]["nan_value"],
            band=band_idx,
            dimensions=band_data[band_idx]["dims"],
        )
        gridvariables.append(variables)

    return ScientificDataset(
        variableMeasured=gridvariables,
        dimensions=dimensions,
        spatialCoverage=place,
        additionalType=AdditionalType.GEOGRAPHIC_RASTER,
    )
