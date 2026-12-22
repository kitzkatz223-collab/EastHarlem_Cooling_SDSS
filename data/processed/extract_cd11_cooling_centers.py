from osgeo import ogr

source_path = "data/processed/cooling_centers_2263.gpkg"
boundary_path = "data/processed/community_district_11.gpkg"
output_path = "data/processed/cooling_centers_cd11.gpkg"

ogr.UseExceptions()

source_ds = ogr.Open(source_path)
boundary_ds = ogr.Open(boundary_path)

source_layer = source_ds.GetLayer(0)
boundary_layer = boundary_ds.GetLayer(0)

boundary_feature = boundary_layer.GetNextFeature()
boundary = boundary_feature.GetGeometryRef().Clone()

driver = ogr.GetDriverByName("GPKG")

try:
    driver.DeleteDataSource(output_path)
except:
    pass

output_ds = driver.CreateDataSource(output_path)

output_layer = output_ds.CreateLayer(
    "cooling_centers_cd11",
    srs=source_layer.GetSpatialRef(),
    geom_type=source_layer.GetGeomType()
)

# Copy all original attribute fields.
source_definition = source_layer.GetLayerDefn()

for i in range(source_definition.GetFieldCount()):
    output_layer.CreateField(source_definition.GetFieldDefn(i))

output_definition = output_layer.GetLayerDefn()

inside_count = 0

for feature in source_layer:
    geometry = feature.GetGeometryRef()

    if boundary.Contains(geometry):
        new_feature = ogr.Feature(output_definition)
        new_feature.SetFrom(feature)
        output_layer.CreateFeature(new_feature)
        new_feature = None
        inside_count += 1

output_ds = None
source_ds = None
boundary_ds = None

print(f"CD11 cooling centers exported: {inside_count}")
print(f"Created: {output_path}")
