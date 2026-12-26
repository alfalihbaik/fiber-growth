"""Spatial helpers for Solo Raya. Geometry is WGS84, distances measured in UTM 49S."""
import json
import numpy as np
import pandas as pd
from shapely.geometry import shape, Point, mapping, Polygon
from shapely.ops import transform, unary_union
from pyproj import Transformer

project = Transformer.from_crs(4326, 32749, always_xy=True).transform

def network_distances(cells, payload):
    data = json.loads(payload)
    if not isinstance(data, dict) or not isinstance(data.get("features"), list) or data.get("type") != "FeatureCollection" or not data.get("features"):
        raise ValueError("Upload GeoJSON FeatureCollection berisi aset.")
    if "crs" in data:
        raise ValueError("GeoJSON harus menggunakan WGS84 tanpa CRS alternatif.")
    geoms=[]
    for f in data["features"]:
        if not isinstance(f, dict) or f.get("type") != "Feature" or not isinstance(f.get("geometry"), dict):
            raise ValueError("Format fitur aset tidak valid.")
        from shapely.errors import GEOSException
        try:
            g = shape(f["geometry"])
        except (AttributeError, IndexError, TypeError, ValueError, KeyError, GEOSException) as exc:
            raise ValueError("Geometri aset tidak valid.") from exc
        if g.geom_type not in ("Point","MultiPoint","LineString","MultiLineString"):
            raise ValueError("Gunakan garis fiber atau titik POP/OLT saja.")
        if g.is_empty or not g.is_valid:
            raise ValueError("Geometri aset tidak valid.")
        x1,y1,x2,y2=g.bounds
        if not (105 <= x1 <= x2 <= 115 and -12 <= y1 <= y2 <= 0):
            raise ValueError("Koordinat aset di luar cakupan Jawa (WGS84).")
        geoms.append(transform(project,g))
    if not geoms:
        raise ValueError("Tidak ada aset.")
    net=unary_union(geoms)
    return pd.Series([transform(project,Point(x,y)).distance(net) if np.isfinite(x) and np.isfinite(y)
                      else np.nan for x,y in zip(cells.lon,cells.lat)], index=cells.index)

def polygons(cells):
    import h3
    features=[]
    for _,r in cells.iterrows():
        boundary=h3.cell_to_boundary(str(r.h3_id))
        geom=Polygon([(lon,lat) for lat,lon in boundary])
        props={}
        for k,v in r.items():
            props[k]=None if pd.isna(v) else v.item() if hasattr(v,"item") else v
        features.append({"type":"Feature","geometry":mapping(geom),"properties":props})
    return {"type":"FeatureCollection","features":features}
