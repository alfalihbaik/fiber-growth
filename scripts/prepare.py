"""Prepare Boyolali audit inputs. Never approve a source automatically."""
import hashlib
import json
from pathlib import Path
import re

import geopandas as gpd
import rasterio
from rasterio.features import geometry_window

raw = Path('data/raw')


def digest(path):
    with path.open('rb') as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1048576), b''):
            h.update(block)
        return h.hexdigest()


def prepare():
    draft = raw / 'manifest.draft.json'
    if draft.exists():
        raise FileExistsError(draft)
    boundary = gpd.read_file(raw / 'boundary.json')
    aoi = boundary[(boundary['@id'] == 9687052) &
                   (boundary.official_name == 'Kabupaten Boyolali')][['name', 'geometry']]
    if len(aoi) != 1 or not aoi.is_valid.all():
        raise ValueError('Inspect OSM relation 9687052')
    region = aoi.geometry.iloc[0]
    from shapely.geometry import box
    if not box(110.35, -7.75, 111, -7.05).contains(region):
        raise ValueError('Enlarge extract bbox')
    aoi.to_file(raw / 'boyolali.geojson')
    roads = gpd.read_file(raw / 'ways.geojsonl', columns=['access', 'highway', 'motor_vehicle'])
    for field in ('access', 'motor_vehicle'):
        roads = roads[~roads[field].isin(['private', 'no'])]
    roads = roads.iloc[sorted(roads.sindex.query(region, predicate="intersects"))]
    roads.to_file(raw / 'roads.gpkg')
    print('AOI km², road features', aoi.to_crs(32749).area.sum()/1e6, len(roads))
    version = re.search(r'osmosis_replication_timestamp=(\S+)', (raw/'osm-header.txt').read_text())[1]
    osm = dict(source_url='https://download.geofabrik.de/asia/indonesia.html',
               version=version, license='ODbL 1.0 © OpenStreetMap contributors',
               original_sha256=(raw/'osm.sha256').read_text().strip(), approved=False)
    manifest = {key: dict(osm, sha256=digest(raw/name)) for key, name in
                [('roads', 'roads.gpkg'), ('aoi', 'boyolali.geojson')]}
    for key, url, release in [
        ('population', 'Population/Global_2015_2030/R2025A/2025/IDN/v1/100m/constrained/idn_pop_2025_CN_100m_R2025A_v1.tif', '2025 R2025A alpha v1'),
        ('buildings', 'Covariates/Global_2015_2030/IDN/buildings/gl/BCB/v1_1/idn_buildings_count_BCB_gl_100m_v1_1.tif', 'Google BCB v1_1')]:
        src = raw / Path(url).name
        dest = raw / (key + '.tif')
        with rasterio.open(src) as ds:
            if ds.crs.to_epsg() != 4326 or ds.count != 1 or ds.nodata is None:
                raise ValueError(f'Inspect {src}')
            w = geometry_window(ds, [region], pad_x=1, pad_y=1)
            with rasterio.open(dest, 'w', driver='GTiff', width=int(w.width), height=int(w.height),
                               count=1, dtype=ds.dtypes[0], crs=ds.crs, nodata=ds.nodata,
                               transform=ds.window_transform(w), compress='deflate') as out:
                values = ds.read(1, window=w, masked=True)
                out.write(values.filled(ds.nodata), 1)
                print(key, ds.res, ds.nodata, values.count(), values.min(), values.max())
        manifest[key] = dict(source_url='https://data.worldpop.org/GIS/'+url,
                             version=release, license='WorldPop CC BY 4.0 (review exceptions)',
                             original_sha256=digest(src), sha256=digest(dest), approved=False)
    draft.write_text(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    prepare()
