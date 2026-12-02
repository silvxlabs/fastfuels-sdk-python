# How to Work with Features

This guide shows how to create features — roads and water bodies from
OpenStreetMap, building footprints from Overture Maps, tree crowns outlined
on a canopy height model, polygons you upload yourself, and custom fuelbed
layersets — and how to read, combine, and manage features you hold. For what
features *are* and how the platform treats them, see
[About features](https://docs.fastfuels.silvxlabs.com/v2/api/explanation/features/)
in the FastFuels documentation. Coming from the v1 SDK? Start with the
[migration guide](migration.md#features).

## Prerequisites

- The FastFuels SDK installed: `pip install fastfuels-sdk`
- A FastFuels API key in the `FASTFUELS_API_KEY` environment variable
- An existing [domain](domains.md) to create features in

## Create a road feature from OpenStreetMap

To extract the road network within a domain's extent:

```python
import fastfuels_sdk.v2 as ff

feature = ff.features.create_road_feature_from_osm(
    domain,
    name="My Roads",
    description="OSM road network",
)

print(feature.status)  # pending
```

Feature generation runs as a background job — the returned feature starts
in `"pending"` status. To include roads just outside the domain, buffer
the query extent by up to 100 meters with `extent_buffer_m`:

```python
feature = ff.features.create_road_feature_from_osm(domain, extent_buffer_m=50)
```

The first argument accepts either a `Domain` or a bare domain id string.

## Create a water feature from OpenStreetMap

To extract water bodies, use the same calling convention:

```python
feature = ff.features.create_water_feature_from_osm(domain, name="My Water")
```

## Create a building feature from Overture Maps

To extract building footprints within a domain's extent:

```python
buildings = ff.features.create_building_feature_from_overture(
    domain, name="My Buildings"
)
buildings.wait()
```

Footprints are clipped at the domain boundary. To let buildings that cross
the boundary extend past it, expand the clip extent by up to 100 meters
with `extent_buffer_m`.

The completed feature has type `"building"` and one row per footprint. The
`height` column is in meters and is null where no height is known;
`height_source` names the dataset that supplied the height, and
`source_dataset` the dataset that supplied the footprint:

```python
>>> buildings.to_geodataframe().head()
  id    height           height_source source_dataset                                           geometry
0  0  4.625676  Microsoft ML Buildings  OpenStreetMap  MULTIPOLYGON (((724128.009 5188464.371, 724128...
1  1  4.458892  Microsoft ML Buildings  OpenStreetMap  POLYGON ((724145.564 5188472.928, 724154.291 5...
2  2  4.970162  Microsoft ML Buildings  OpenStreetMap  POLYGON ((724180.066 5188479.783, 724203.65 51...
3  3  4.890904  Microsoft ML Buildings  OpenStreetMap  POLYGON ((724219.791 5188471.589, 724219.769 5...
4  4  5.570943  Microsoft ML Buildings  OpenStreetMap  POLYGON ((724106.096 5188519.186, 724107.93 51...
```

The Overture release that was read is recorded on the feature's source,
and the data's license and required citation on its `attributions`:

```python
>>> buildings.source["release"]
'2026-10-21.0'
>>> buildings.attributions[0].citation
'© OpenStreetMap contributors, Overture Maps Foundation'
```

To burn footprints into a fuel grid or remove the trees inside them, see
[Mask out features](creating-grids.md#mask-out-features) and
[Remove trees inside features](modify-treat-inventories.md#remove-trees-inside-features).

## Outline tree crowns on a canopy height model

To outline each detected tree's crown, pass a completed canopy height model
(CHM) grid at 2 m resolution or finer and an inventory detected from that
**same** grid with `create_tree_inventory_from_chm_grid`. The API rejects
any other inventory with a 422:

```python
chm = ff.grids.create_canopy_height_grid_from_meta(domain, output_resolution_m=1)
chm.wait()

trees = ff.inventories.create_tree_inventory_from_chm_grid(domain, chm)
trees.wait()

crowns = ff.features.create_crown_feature_from_chm(domain, trees, chm)
crowns.wait()
```

The completed feature has type `"crown"` and one row per crown, keyed by
the seed tree's `tree_id`:

```python
>>> crowns.to_geodataframe().head()
  id  tree_id                                           geometry
0  0        1  POLYGON ((720379 5190852, 720379 5190849, 7203...
1  1        2  POLYGON ((720471 5190852, 720471 5190849, 7204...
2  2        3  POLYGON ((720504 5190852, 720504 5190850, 7205...
3  3        4  POLYGON ((720508 5190852, 720508 5190848, 7205...
4  4        5  POLYGON ((720570 5190852, 720570 5190850, 7205...
```

To tune segmentation, pass `crown_segmentation=` as a mapping of the
`ChmCrownSegmentation` fields (e.g. `{"max_crown_radius": 6.0}`); the API
default is used for any field left out. To voxelize these crowns, see
[Voxelize measured crowns](inventories.md#voxelize-measured-crowns).

## Upload road, water, or building polygons

To create a road, water, or building feature from your own polygons, upload
a GeoJSON FeatureCollection of Polygon or MultiPolygon geometries. The
upload is synchronous — the returned feature is already `"completed"`:

```python
import json
import fastfuels_sdk.v2 as ff

with open("fire_roads.geojson") as f:
    geojson = json.load(f)

my_roads = ff.features.create_road_feature_from_geojson(
    domain, geojson, name="Fire Roads"
)

print(my_roads.status)  # completed
```

The CRS is read from the FeatureCollection's `crs` member; without one,
coordinates are read as EPSG:4326. The polygons are reprojected to the
domain CRS and clipped to the domain, and each feature's `properties`
become columns of the feature data:

```python
>>> my_roads.to_geodataframe()
  id surface                                           geometry
0  0  gravel  POLYGON ((720292 5189546, 720292 5190752, 7202...
```

To let polygons that cross the boundary extend past it, expand the clip
extent by up to 100 meters with `extent_buffer_m`.

To upload from a GeoPandas GeoDataFrame instead, use the
`..._from_geodataframe` variant — the GeoDataFrame's CRS is forwarded
as-is:

```python
import geopandas as gpd

gdf = gpd.read_file("fire_roads.gpkg")
my_roads = ff.features.create_road_feature_from_geodataframe(domain, gdf)
```

Water and building polygons use the same calling convention:

| Type | From GeoJSON | From a GeoDataFrame |
|---|---|---|
| Road | `create_road_feature_from_geojson` | `create_road_feature_from_geodataframe` |
| Water | `create_water_feature_from_geojson` | `create_water_feature_from_geodataframe` |
| Building | `create_building_feature_from_geojson` | `create_building_feature_from_geodataframe` |

## Upload disturbance polygons

To record disturbances such as fire perimeters or treatment units, upload
polygons with a LANDFIRE FDist code on each one. Each feature's `properties`
must include an integer `fdist`; `name`, `type`, `year` and `severity` are
optional labels:

```python
gdf = gpd.read_file("fire_perimeters.gpkg")
gdf["fdist"] = 111  # fire, low severity, in the year being mapped

disturbances = ff.features.create_disturbance_feature_from_geodataframe(
    domain, gdf, name="Fire Perimeters"
)
```

To upload a GeoJSON FeatureCollection instead, use
`create_disturbance_feature_from_geojson`. It takes the same arguments as the
other GeoJSON uploads above. The API rejects an invalid `fdist` code with a
422 error. The codes are defined in the
[LANDFIRE FDist dictionary](https://landfire.gov/fuel/fdist).

## Combine features of the same type

To combine several completed features of one type into a single new feature
— for example, OSM roads plus roads you uploaded — pass them to
`concatenate_road_features`, `concatenate_water_features`, or
`concatenate_building_features`. Features and feature ids can be mixed:

```python
osm_roads = ff.features.create_road_feature_from_osm(domain).wait()

all_roads = ff.features.concatenate_road_features(
    domain, [osm_roads, my_roads.id], name="All Roads"
)
print(all_roads.status)  # completed
```

The new feature holds the inputs' rows in the order given, with a
`source_feature_id` column naming the input each row came from. The inputs
are left unchanged:

```python
>>> all_roads.to_geodataframe().groupby("source_feature_id", sort=False).size()
source_feature_id
be7c6658c0a5403097c5562f0268a172    43
8cca15f60fd441d2b4e6497918f84169     1
dtype: int64
```

Pass between 2 and 100 features, each once. Features of another type, in
another domain, or not yet completed are rejected with an
`UnprocessableEntityException`.

## Wait for a feature to complete

To block until a feature job finishes:

```python
feature.wait(verbose=True)
```

```text
Feature 36573c0205d147a08011693b7894c0fb: pending (5s)
Feature 36573c0205d147a08011693b7894c0fb: running (15s)
Feature 36573c0205d147a08011693b7894c0fb: completed (20s)
```

`wait` polls until the job reaches a terminal status and returns the
feature (so calls chain). By default it waits indefinitely; pass `timeout`
(seconds) to bound the wait, which raises `TimeoutError` if exceeded. A
failed job raises `JobFailedError`, carrying the API's `code`, `message`,
`suggestion`, and `retryable` (`True` when an outside data source failed, so
the same request can succeed later). To wait on several jobs at once, use
`ff.wait_all`:

```python
roads = ff.features.create_road_feature_from_osm(domain)
water = ff.features.create_water_feature_from_osm(domain)

ff.wait_all([roads, water])  # jobs run server-side in parallel
```

Once completed, the feature's `georeference` reports the CRS and bounds of
the generated data:

```python
print(feature.georeference.crs)     # 'EPSG:32611'
print(feature.georeference.bounds)  # [720192.0, 5189446.0, 721918.0, 5190852.0]
```

## Upload a custom layerset

A layerset is a FeatureCollection of fuelbed polygons you supply
yourself. Unlike OSM features, the upload is synchronous — the returned
feature is already `"completed"`.

!!! warning "Projected CRS required"
    The FeatureCollection's `crs` member must declare a **projected** CRS
    (e.g. EPSG:5070 or a UTM zone). Geographic coordinates (EPSG:4326)
    are rejected, because rasterization requires cell sizes in meters.

Each polygon's `properties` must carry the fuelbed input columns
`fuel_type`, `fuel_loading`, `fuel_height`, `percent_cover`, and
`distribution` (`"homogeneous"`, `"random_clusters"`, or
`"uniform_random"`):

```python
import json
import fastfuels_sdk.v2 as ff

with open("fuelbeds.geojson") as f:  # projected CRS + fuelbed properties
    geojson = json.load(f)

feature = ff.features.create_layerset_feature_from_geojson(
    domain, geojson, name="My Fuelbeds"
)

print(feature.status)  # completed
```

To upload from a GeoPandas GeoDataFrame instead, reproject first if
needed — the GeoDataFrame's CRS is forwarded as-is:

```python
import geopandas as gpd

gdf = gpd.read_file("fuelbeds.shp").to_crs(epsg=5070)
feature = ff.features.create_layerset_feature_from_geodataframe(domain, gdf)
```

## Rasterize a layerset into a grid

A completed layerset feature carries vector fuelbed polygons; to burn them
onto a raster grid, call `rasterize`. It returns a pending
[`Grid`](working-with-grids.md):

```python
grid = feature.rasterize(output_resolution_m=2.0)
grid.wait()
```

`rasterize` takes the same alignment arguments as the grid creators
(`output_resolution_m`, `align_to`, `align`, `resampling`) plus an
`overlap_method` controlling how overlapping polygons resolve. See
[Align grids to each other](creating-grids.md#align-grids-to-each-other)
for the alignment model.

## Retrieve an existing feature

To fetch a feature using its domain and feature IDs:

```python
feature = ff.get_feature(domain, "36573c0205d147a08011693b7894c0fb")
```

## Refresh feature data

To reload a feature's latest state from the API (for example, to check job
progress yourself) in place:

```python
feature.refresh()
print(feature.status)
```

`refresh` updates the feature in place and returns it. To fetch a separate
copy by ID instead, use `ff.get_feature(domain, feature.id)`.

## Access feature data

For most workflows, retrieve everything at once as a GeoDataFrame.
`to_geodataframe()` creates a temporary Parquet export of the feature,
downloads it, reads it with GeoPandas, and deletes the export:

```python
gdf = feature.to_geodataframe()

print(len(gdf))   # 43
print(gdf.crs)    # EPSG:32611
```

!!! warning
    Each `to_geodataframe()` call uses one weekly export dispatch, and
    deleting the temporary export does not refund it. While the export
    exists, it also counts against your export quotas.

Or as a single GeoJSON FeatureCollection:

```python
data = feature.get_data()
print(len(data["features"]))  # 43
```

The API also serves the data in partitions. To retrieve the data partition
by partition, read the partition layout first:

```python
metadata = feature.get_data_metadata()
print(metadata.total_features)   # 43
print(metadata.partition_count)  # 1

for index in range(metadata.partition_count):
    partition = feature.get_data_partition(index)  # GeoJSON FeatureCollection
```

Data is only available once the feature is `"completed"` — earlier calls
raise `UnprocessableEntityException`.

## Export a feature

To export a feature to a downloadable file and save it, call `export` with
a format — `"parquet"` (the stored GeoParquet, zipped; default),
`"geopackage"`, `"geodatabase"` (zipped), or `"shapefile"` (zipped) — and
chain the export job's `wait` into `to_file`:

```python
export = feature.export(format="geopackage")
export.wait().to_file("roads.gpkg")
```

For managing exports, see the [Exports guide](exports.md).

## Update feature properties

To modify a feature's name, description, or tags:

```python
feature.update(name="New Name", tags=["roads", "osm"])
```

`update` changes the feature in place and returns it. Only the fields you
pass are sent; passing none makes no API call.

## List features

To list features in a domain:

```python
features = ff.list_features(domain)
```

To list features across all your domains, omit the domain:

```python
all_features = ff.list_features()
```

Narrow the results with filters:

```python
roads = ff.list_features(domain, feature_type="road")
buildings = ff.list_features(domain, feature_type="building")
crowns = ff.list_features(domain, feature_type="crown")
osm_features = ff.list_features(domain, product="osm")
tagged = ff.list_features(domain, tag="roads")
```

Sort a page by name, creation time, or modification time:

```python
newest_first = ff.list_features(
    domain,
    sort_by="created_on",
    sort_order="descending",
)
```

## Delete a feature

To permanently delete a feature and its generated data:

```python
feature.delete()
```

Deleting a domain with `domain.delete(force=True)` also deletes all of its
features.

## Error handling

Wrapper functions and methods raise typed exceptions from
`fastfuels_sdk.v2.exceptions`:

```python
import fastfuels_sdk.v2 as ff
from fastfuels_sdk.v2.exceptions import (
    NotFoundException,
    UnprocessableEntityException,
)

try:
    feature = ff.get_feature(domain, "does-not-exist")
except NotFoundException:
    print("No such feature (or you don't have access to it)")

try:
    metadata = pending_feature.get_data_metadata()
except UnprocessableEntityException as exc:
    print(exc.detail)
    # features/36573c0205d147a08011693b7894c0fb status is 'pending',
    # expected 'completed'.
```
