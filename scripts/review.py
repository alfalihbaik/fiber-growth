"""Inspect 30 actual pilot cells against road, point and population inputs."""
from pathlib import Path

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
import rasterio
from rasterio.features import geometry_window
from shapely.geometry import Polygon

raw = Path('data/raw')
out = Path('data/processed')
df = pd.read_csv(out/'boyolali.audit.csv')
valid = df[df.data_quality == 'ok'].sort_values('population_density')
edges = df[df.cell_fraction < .2].sort_values('cell_fraction')
sample = pd.concat([valid.tail(10), valid.head(10), edges.iloc[::max(1,len(edges)//10)].head(10)])
sample.to_csv(out/'review.csv', index=False)
region = gpd.read_file(raw/'boyolali.geojson').geometry.iloc[0]
roads = gpd.read_file(raw/'roads.gpkg')
points = gpd.read_file(raw/'building_points.geojson')
sheet = Image.new('RGB', (1000, 1200), 'white')
with rasterio.open(raw/'population.tif') as src:
    for i, row in enumerate(sample.itertuples()):
        cell = Polygon([(x,y) for y,x in h3.cell_to_boundary(row.h3_id)])
        tile = Image.new('RGB', (200, 200), '#eeeeee')
        draw = ImageDraw.Draw(tile)
        x0, y0 = cell.centroid.coords[0]
        def xy(x,y):
            return (100+16500*(x-x0), 95-16500*(y-y0))
        w = geometry_window(src, [cell])
        values = src.read(1, window=w, masked=True)
        affine = src.window_transform(w)
        for r,c in zip(*np.nonzero(~np.ma.getmaskarray(values))):
            v = float(values[r,c])
            draw.rectangle([xy(*(affine*(c,r))),xy(*(affine*(c+1,r+1)))],
                           fill=(255, int(250-min(v*4,150)), 190))
        for layer, color in [(roads,'#667788'), (points,'#0045af')]:
            for geom in layer.geometry.iloc[layer.sindex.query(cell, predicate='intersects')]:
                if geom.geom_type == 'Point':
                    draw.point(xy(geom.x, geom.y), fill=color)
                else:
                    draw.line([xy(*p) for p in geom.coords], fill=color)
        draw.line([xy(*p) for p in cell.exterior.coords], fill='black', width=2)
        for segment in getattr(region.boundary.intersection(cell), 'geoms', [region.boundary.intersection(cell)]):
            if not segment.is_empty:
                draw.line([xy(*p) for p in segment.coords], fill='red', width=3)
        draw.text((6,181), row.h3_id, fill='black')
        sheet.paste(tile, (i%5*200, i//5*200))
sheet.save(out/'review.png')
