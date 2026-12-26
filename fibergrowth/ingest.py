"""Build H3 snapshot from already acquired, licensed data; no synthetic fallback."""
import argparse
from collections import Counter
from contextlib import nullcontext
import shapely
from rasterio.mask import mask
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
import h3
import rasterio
from rasterio.features import geometry_window
from rasterio.errors import WindowError
from shapely.geometry import Polygon, mapping
from shapely.ops import transform
from pyproj import Transformer
from .geo import project

def read_manifest(path, paths, *, audit=False):
    manifest=json.loads(Path(path).read_text())
    for key,p in paths.items():
        row=manifest.get(key,{})
        if not all(row.get(k) for k in ("source_url","version","license","sha256")):
            raise ValueError(f"Manifest incomplete: {key}")
        if not audit and row.get("approved") is not True:
            raise ValueError(f"Source not approved: {key}")
        digest=hashlib.sha256()
        with open(p,"rb") as f:
            for block in iter(lambda:f.read(1024*1024),b""):
                digest.update(block)
        if digest.hexdigest()!=row["sha256"]:
            raise ValueError(f"Checksum mismatch: {key}")
    return manifest

def raster_count(ds, geom):
    """Fractional pixel counts, assuming uniform distribution within source pixel."""
    if ds.crs is None:
        raise ValueError("Raster CRS is required.")
    g = geom if ds.crs == rasterio.crs.CRS.from_epsg(4326) else transform(
        Transformer.from_crs(4326, ds.crs, always_xy=True).transform, geom)
    if g.area<=0:
        return np.nan,0.
    try:
        w=geometry_window(ds,[mapping(g)])
    except WindowError:
        return np.nan,0.
    values=ds.read(1,window=w,masked=True)
    affine=ds.window_transform(w)
    valid = ~np.ma.getmaskarray(values) & np.isfinite(values.data) & (values.data >= 0)
    i, j = np.nonzero(valid)
    if not len(i):
        return np.nan, 0.
    x, y = affine * (j[:, None] + [0, 1, 1, 0], i[:, None] + [0, 0, 1, 1])
    pixels = shapely.polygons(np.stack((x, y), axis=-1))
    overlap = shapely.area(shapely.intersection(pixels, g))
    if not overlap.sum():
        return np.nan, 0.
    total = (values.data[valid] * overlap / shapely.area(pixels)).sum()
    return float(total), min(1., float(overlap.sum() / g.area))


def reference_total(path, region):
    """Independent pixel-centre zonal sum for the pilot (no H3)."""
    with rasterio.open(path) as ds:
        area = region.to_crs(ds.crs)
        values, _ = mask(ds, area.geometry, crop=True, filled=False, indexes=1)
        values = values.compressed()
        values = values[np.isfinite(values) & (values >= 0)]
        if not len(values):
            raise ValueError(f"No valid raster data: {path}")
        return float(values.sum(dtype=np.float64))


def build(aoi_path,pop_path,building_path,road_path):
    aoi=gpd.read_file(aoi_path).to_crs(4326)
    if aoi.empty or not aoi.geometry.is_valid.all() or not aoi.geom_type.isin(["Polygon","MultiPolygon"]).all():
        raise ValueError("AOI invalid.")
    region=aoi.geometry.union_all()
    xmin,ymin,xmax,ymax=region.bounds
    if not (108<=xmin<=xmax<=112 and -10<=ymin<=ymax<=-5):
        raise ValueError("Pipeline uses UTM 49S and is scoped to Central Java pilot.")
    roads=gpd.read_file(road_path,bbox=None).to_crs(4326)
    if roads.empty or not roads.geometry.is_valid.all() or not roads.geom_type.isin(["LineString","MultiLineString"]).all():
        raise ValueError("Input road layer is required and must contain valid lines.")
    roads=roads.iloc[sorted(roads.sindex.query(region, predicate="intersects"))].to_crs(32749)
    if roads.empty:
        raise ValueError("No roads in AOI.")
    keys=h3.h3shape_to_cells_experimental(h3.geo_to_h3shape(mapping(region)),8,contain="overlap")
    rows=[]
    points = Path(building_path).suffix.lower() == ".geojson"
    if points:
        mapped = gpd.read_file(building_path).to_crs(4326)
        if not mapped.geom_type.eq("Point").all() or not mapped.is_valid.all():
            raise ValueError("Expected deduplicated building points")
        shapely.prepare(region)
        inside = mapped[shapely.covers(region, mapped.geometry.array)]
        counts = Counter(h3.latlng_to_cell(y, x, 8) for x, y in zip(inside.geometry.x, inside.geometry.y))
    source = nullcontext() if points else rasterio.open(building_path)
    with rasterio.open(pop_path) as pop, source as buildings:
        for key in sorted(set(keys)):
            full=Polygon([(lon,lat) for lat,lon in h3.cell_to_boundary(key)])
            geom=full.intersection(region)
            if geom.is_empty or geom.area==0: continue
            p=transform(project,geom)
            km2=p.area/1e6
            fraction=p.area/transform(project,full).area
            n, pc = raster_count(pop, geom)
            if points:
                b = counts.get(key, np.nan)
                bc = np.nan  # Mapping completeness unknown, never report as 100%.
            else:
                b, bc = raster_count(buildings, geom)
            # Union geometries to avoid counting coincident line segments multiple times.
            indices=roads.sindex.query(p,predicate="intersects")
            cut=roads.iloc[indices].geometry.intersection(p)
            length=cut.union_all().length if len(cut) else 0.
            center=geom.representative_point()
            coverage = pc if points else min(pc, bc)
            quality="ok" if coverage>=.8 and fraction>=.2 and np.isfinite(b) and (n>0 or b>0) else "low"
            rows.append(dict(h3_id=key,lat=center.y,lon=center.x,area_km2=km2,
                             cell_fraction=fraction,population_coverage=pc,building_coverage=bc,
                             population_est=n,building_count_est=b,
                             population_density=n/(km2*pc) if pc>=.8 else np.nan,
                             building_density=b/km2 if points else (b/(km2*bc) if bc>=.8 else np.nan),
                             building_source="OSM" if points else "raster",
                             road_length_m=length,road_density=length/1000/km2,
                             coverage_ratio=coverage,data_quality=quality))
    if not rows: raise ValueError("No cells produced.")
    df = pd.DataFrame(rows)
    if points and df.building_count_est.sum() != len(inside):
        raise ValueError("Building allocation mismatch")
    return df

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("aoi","population","buildings","roads","manifest","output"):
        p.add_argument("--"+k,required=True)
    p.add_argument("--audit", action="store_true", help="Unapproved inputs, QA only")
    a=p.parse_args()
    dest = Path(a.output)
    if a.audit and not dest.name.endswith(".audit.csv"):
        p.error("Use *.audit.csv for unapproved data")
    paths={k:getattr(a,k) for k in ("aoi","population","buildings","roads")}
    manifest=read_manifest(a.manifest,paths,audit=a.audit)
    points = Path(a.buildings).suffix.lower() == ".geojson"
    if points and (not a.audit or manifest["buildings"].get("method") != "osm_point_on_surface"):
        raise ValueError("OSM points require --audit and method osm_point_on_surface")
    df=build(a.aoi,a.population,a.buildings,a.roads)
    region = gpd.read_file(a.aoi)
    qa = dict(manifest=manifest, audit_only=a.audit, cells=len(df),
              eligible=int(df.data_quality.eq("ok").sum()),
              low_coverage=int((df.coverage_ratio < .8).sum()),
              edge=int((df.cell_fraction < .2).sum()),
              no_roads=int(df.road_length_m.eq(0).sum()))
    for key, column in [("population", "population_est"), ("buildings", "building_count_est")]:
        if points and key == "buildings":
            qa[key] = dict(mapped=int(df[column].sum()), unobserved=int(df[column].isna().sum()))
            continue
        ref = reference_total(paths[key], region)
        if ref == 0 and not df[column].gt(0).any():
            raise ValueError(f"{key}: all zero in AOI, check source coverage")
        total = float(df[column].sum(min_count=1))
        delta = abs(total - ref)
        qa[key] = dict(total=total, pixel_center=ref, missing=int(df[column].isna().sum()),
                       within_tolerance=delta <= .01 * ref)
        if not a.audit and delta > .01 * ref:
            raise ValueError(f"{key}: AOI discrepancy >1%, inspect with --audit")
    if not qa["eligible"] or df.h3_id.duplicated().any():
        raise ValueError("Empty or duplicate eligible snapshot")
    df["audit_only"] = a.audit
    df["kab_kota"] = "Boyolali" if points and region.get("name", pd.Series(dtype=str)).eq("Boyolali").any() else "AOI"
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".tmp")
    df.to_csv(tmp, index=False)
    qa["snapshot_sha256"] = hashlib.sha256(tmp.read_bytes()).hexdigest()
    report = dest.with_suffix(".qa.json")
    report.write_text(json.dumps(qa, indent=2, allow_nan=False))
    tmp.replace(dest)
    print(json.dumps({k:v for k,v in qa.items() if k!="manifest"},indent=2))

if __name__=="__main__":main()
