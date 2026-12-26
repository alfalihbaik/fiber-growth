"""Build H3 snapshot from already acquired, licensed data; no synthetic fallback."""
import argparse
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

def read_manifest(path, paths):
    manifest=json.loads(Path(path).read_text())
    for key,p in paths.items():
        row=manifest.get(key,{})
        if not all(row.get(k) for k in ("source_url","version","license","sha256")):
            raise ValueError(f"Manifest incomplete: {key}")
        if row.get("approved") is not True:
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
    g=transform(Transformer.from_crs(4326,ds.crs,always_xy=True).transform,geom)
    if g.area<=0:
        return np.nan,0.
    try:
        w=geometry_window(ds,[mapping(g)])
    except WindowError:
        return np.nan,0.
    values=ds.read(1,window=w,masked=True)
    affine=ds.window_transform(w)
    total=0.; area=0.
    for i in range(values.shape[0]):
        for j in range(values.shape[1]):
            v=values[i,j]
            if np.ma.is_masked(v) or not np.isfinite(v) or v<0:
                continue
            pixel=Polygon([affine*(j,i),affine*(j+1,i),affine*(j+1,i+1),affine*(j,i+1)])
            overlap=pixel.intersection(g).area
            if overlap:
                total+=float(v)*overlap/pixel.area
                area+=overlap
    coverage=min(1.,area/g.area)
    return (total if area else np.nan),coverage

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
    roads=roads[roads.intersects(region)].to_crs(32749)
    keys=h3.h3shape_to_cells_experimental(h3.geo_to_h3shape(mapping(region)),8,contain="overlap")
    rows=[]
    with rasterio.open(pop_path) as pop,rasterio.open(building_path) as buildings:
        for key in sorted(set(keys)):
            full=Polygon([(lon,lat) for lat,lon in h3.cell_to_boundary(key)])
            geom=full.intersection(region)
            if geom.is_empty or geom.area==0: continue
            p=transform(project,geom)
            km2=p.area/1e6
            fraction=p.area/transform(project,full).area
            n,pc=raster_count(pop,geom); b,bc=raster_count(buildings,geom)
            # Union geometries to avoid counting coincident line segments multiple times.
            indices=roads.sindex.query(p,predicate="intersects")
            cut=roads.iloc[indices].geometry.intersection(p)
            length=cut.union_all().length if len(cut) else 0.
            center=geom.representative_point()
            coverage=min(pc,bc)
            quality="ok" if coverage>=.8 and fraction>=.2 else "low"
            rows.append(dict(h3_id=key,lat=center.y,lon=center.x,area_km2=km2,
                             cell_fraction=fraction,population_est=n,building_count_est=b,
                             population_density=n/(km2*pc) if pc>=.8 else np.nan,
                             building_density=b/(km2*bc) if bc>=.8 else np.nan,
                             road_length_m=length,road_density=length/1000/km2,
                             coverage_ratio=coverage,data_quality=quality))
    if not rows: raise ValueError("No cells produced.")
    return pd.DataFrame(rows)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ("aoi","population","buildings","roads","manifest","output"):
        p.add_argument("--"+k,required=True)
    a=p.parse_args()
    paths={k:getattr(a,k) for k in ("aoi","population","buildings","roads")}
    manifest=read_manifest(a.manifest,paths)
    df=build(a.aoi,a.population,a.buildings,a.roads)
    dest=Path(a.output);dest.parent.mkdir(parents=True,exist_ok=True)
    tmp=dest.with_suffix(".tmp");df.to_csv(tmp,index=False);tmp.replace(dest)
    qa={"manifest":manifest,"cells":len(df),"eligible":int(df.data_quality.eq("ok").sum()),
        "low_coverage":int(df.data_quality.ne("ok").sum()),"population_sum":float(df.population_est.sum()),
        "building_sum":float(df.building_count_est.sum()),"note":"Estimated counts; validate totals and road coverage manually before use."}
    dest.with_suffix(".qa.json").write_text(json.dumps(qa,indent=2))
    print(json.dumps({k:v for k,v in qa.items() if k!="manifest"},indent=2))

if __name__=="__main__":main()
