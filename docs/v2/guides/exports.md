# How to Export Data

This guide shows how to package FastFuels data into downloadable files: a
[grid](working-with-grids.md) as GeoTIFF, NetCDF, or Zarr; an
[inventory](inventories.md) as Parquet, CSV, GeoJSON, or GeoPackage; or
several grids assembled into a fire-behavior landscape or a QUIC-Fire
archive. Export a single resource with its `export` method; assemble a
landscape or QUIC-Fire archive from several grids with the functions in
`ff.exports`. Every export runs as a background job and exposes a signed
download URL when it completes.

## Prerequisites

- The FastFuels SDK installed: `pip install fastfuels-sdk`
- A FastFuels API key in the `FASTFUELS_API_KEY` environment variable
- A completed resource to export — a [grid](creating-grids.md) or an
  [inventory](inventories.md)

## Export and download a grid

To export a completed grid and save the file, chain create → `wait` →
`to_file`:

```python
import fastfuels_sdk.v2 as ff

export = grid.export(format="geotiff")  # or "netcdf", "zarr"
export.wait().to_file("elevation.tif")
```

`grid.export` returns a pending [`Export`](#work-with-an-export-you-hold);
`wait()` blocks until the file is packaged, and `to_file` streams it to
disk and returns its path. GeoTIFF applies to 2D grids; export 3D voxel
grids as `"netcdf"` or `"zarr"`. Pass `bands=` to export a subset of the grid's bands.

If `to_file` is given an existing directory, the file lands inside it
under the export's default filename:

```python
>>> export.wait().to_file("outputs/")
PosixPath('outputs/export.tif')
```

## Export and download an inventory

The same flow exports an inventory's tree records — `"parquet"` (zipped,
default), `"csv"`, `"geojson"`, or `"geopackage"`, with `columns=` for a
column subset:

```python
export = inventory.export(format="csv")
path = export.wait().to_file("trees.csv")
```

```python
>>> path.read_text().splitlines()[0]
'x,y,fia_species_code,fia_status_code,dbh,height,crown_ratio'
```

## Create a fire-behavior landscape

To create an 8-band LANDFIRE-style GeoTIFF for FlamMap, IFTDSS, or WFDSS,
assign the terrain, fuel-model, and canopy roles to completed 30 m grids:

```python
export = ff.exports.create_landscape_export(
    domain,
    fire_behavior_fuel_model="fbfm40",
    elevation=(topography, "elevation"),
    slope=(topography, "slope"),
    aspect=(topography, "aspect"),
    fuel_model=(fuel_models, "fbfm"),
    canopy_cover=(canopy, "cc"),
    canopy_height=(canopy, "chm"),
    canopy_base_height=(canopy, "cbh"),
    canopy_bulk_density=(canopy, "cbd"),
    name="Landscape",
)
export.wait().to_file("landscape.tif")
```

Use `fire_behavior_fuel_model="fbfm13"` with an FBFM13 source. To export a
different domain-anchored cell size, pass `resolution_m=` after building all
role grids at that resolution. To preserve an existing lattice instead, pass
`align_to=<grid>`. The exporter can crop oversized inputs but does not
resample or reproject them; use the grid alignment options before exporting
if the API reports an alignment error.

## Bundle grids for QUIC-Fire

`create_quicfire_export` packages surface fuel, canopy fuel, and
(optionally) topography grids into a zip archive that QUIC-Fire loads
directly. Each role is a `(grid, band)` pair; the five main roles
produce `treesrhof.dat`, `treesmoist.dat`, and `treesfueldepth.dat`:

```python
export = ff.exports.create_quicfire_export(
    domain,
    canopy_bulk_density=(voxels, "bulk_density.foliage.live"),
    canopy_moisture=(voxels, "fuel_moisture.live"),
    surface_fuel_load=(surface, "fuel_load.1hr"),
    surface_fuel_depth=(surface, "fuel_depth"),
    surface_moisture=(surface, "fuel_moisture.1hr"),
    name="QUIC-Fire bundle",
)
export.wait().to_file("outputs/")
```

```python
>>> import zipfile
>>> sorted(zipfile.ZipFile("outputs/QUIC-Fire_bundle.zip").namelist())
['domain.geojson', 'metadata.json', 'treesfueldepth.dat', 'treesmoist.dat', 'treesrhof.dat']
```

Here `voxels` is a [3D tree fuel grid](inventories.md#voxelize-into-a-3d-fuel-grid)
carrying bulk density and moisture bands, and `surface` is a 2D grid carrying
fuel load, depth, and moisture bands — for example a
[uniform grid](creating-grids.md#uniform-grids) with `fuel_load.1hr`,
`fuel_depth`, and `fuel_moisture.1hr`. Each role names its own grid, so the
roles can come from different grids: the
[Export QUIC-Fire inputs tutorial](../tutorials/export_to_quicfire.md) takes
surface load and depth from an
[FBFM40 lookup grid](creating-grids.md#look-up-fuel-parameters-from-fbfm40-codes)
(`fuel_load.fine_dead`, `fuel_depth`) and surface moisture from a uniform
grid.

Two optional roles extend the bundle: `topography=(grid, "elevation")`
adds `topo.dat`, and the SAVR pair (`canopy_savr=` + `surface_savr=`,
both or neither) adds `treesss.dat`. To leave out the canopy, see
[Export surface fuels only](#export-surface-fuels-only).

The fire grid — the lattice everything is sliced onto — defaults to the
domain bounding box at 2 m horizontal / 1 m vertical. Change it with
`horizontal_resolution_m=` / `vertical_resolution_m=`, or define it from
an existing grid's lattice with `align_to=<grid>`. Every role grid must be
lattice-aligned with the fire grid and cover its full extent — the
exporter crops oversized grids by integer slicing but never resamples, so
build the roles on the fire grid's lattice (see
[Align grids to each other](creating-grids.md#align-grids-to-each-other)).

### Export surface fuels only

To export a QUIC-Fire bundle with no canopy, leave out `canopy_bulk_density`
and `canopy_moisture`:

```python
export = ff.exports.create_quicfire_export(
    domain,
    surface_fuel_load=(surface, "fuel_load.1hr"),
    surface_fuel_depth=(surface, "fuel_depth"),
    surface_moisture=(surface, "fuel_moisture.1hr"),
    name="Surface only",
)
path = export.wait().to_file("outputs/")
```

```python
>>> import json, zipfile
>>> with zipfile.ZipFile(path) as archive:
...     fire_grid = json.loads(archive.read("metadata.json"))["fire_grid"]
>>> {key: fire_grid[key] for key in ("nx", "ny", "nz", "dx", "dz")}
{'nx': 225, 'ny': 136, 'nz': 1, 'dx': 2.0, 'dz': 1.0}
```

The fire grid has one layer (`nz = 1`), and each `.dat` file holds one
`ny * nx` record. Give both canopy roles or neither; the API rejects a
request with only one. In a surface-only export, give `surface_savr=` alone
to add `treesss.dat`; `canopy_savr=` is rejected.

To set the layer height, pass `vertical_resolution_m=`. It also works with
`align_to=<grid>`, which takes the horizontal lattice from that grid:

```python
export = ff.exports.create_quicfire_export(
    domain,
    surface_fuel_load=(surface, "fuel_load.1hr"),
    surface_fuel_depth=(surface, "fuel_depth"),
    surface_moisture=(surface, "fuel_moisture.1hr"),
    align_to=surface,
    vertical_resolution_m=0.5,
)
```

With the canopy roles, `vertical_resolution_m` must equal the canopy grid's
vertical resolution.

## Work with an export you hold

An `Export` is a job resource like any other: `wait(timeout=, verbose=)`
polls it to a terminal status (raising `JobFailedError` on failure),
`refresh()` reloads it in place, `update(name=, description=, tags=)`
edits its metadata, and `delete()` removes it along with the packaged
file.

The signed download URL fills in on completion and expires after
`expiration_days` (max 7, the default):

```python
>>> export.signed_url[:50]
'https://storage.googleapis.com/silvx-fastfuels-exp'
>>> export.expires_on
datetime.datetime(2026, 6, 17, 15, 5, 46, 885537, tzinfo=datetime.timezone.utc)
```

Downloading before the job completes raises a `ValueError`:

```python
>>> pending_export.to_file("outputs/")
ValueError: Cannot download an export with status 'pending'. Call .wait() until it completes first.
```

Exports are addressed by their ID alone — no domain in the path:

```python
export = ff.get_export("4a56bae0cd5e481aa1617cb894a9a7f3")
```

## List exports

To list your exports, optionally narrowed to a domain, a source name
(the format, `"landscape"`, or `"quicfire"`), or a tag:

```python
exports = ff.list_exports(domain)
landscapes = ff.list_exports(source="landscape")
bundles = ff.list_exports(source="quicfire")
tagged = ff.list_exports(tag="run-42")
```

## Error handling

Wrapper functions and methods raise typed exceptions from
`fastfuels_sdk.v2.exceptions`:

```python
import fastfuels_sdk.v2 as ff
from fastfuels_sdk.v2.exceptions import NotFoundException

try:
    export = ff.get_export("does-not-exist")
except NotFoundException:
    print("No such export (or you don't have access to it)")
```

## Next steps

- Build the grids that feed an export — see
  [Creating grids](creating-grids.md) and
  [Tree inventories](inventories.md)
- Full signatures — see the [Reference](../reference.md)
