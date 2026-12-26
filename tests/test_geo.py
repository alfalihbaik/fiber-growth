import importlib.util
import json
import unittest
import numpy as np
import pandas as pd

HAS_GIS = all(importlib.util.find_spec(x) is not None for x in
              ("shapely","pyproj","h3","geopandas","rasterio"))
@unittest.skipUnless(HAS_GIS,"GIS dependencies not installed")
class TestGIS(unittest.TestCase):
    def test_distance_to_asset(self):
        from fibergrowth.geo import network_distances
        locations=pd.DataFrame({"lon":[110.8,110.81],"lat":[-7.5,-7.5]})
        assets={"type":"FeatureCollection","features":[{"type":"Feature",
            "properties":{},"geometry":{"type":"Point","coordinates":[110.8,-7.5]}}]}
        d=network_distances(locations,json.dumps(assets))
        self.assertAlmostEqual(d.iloc[0],0)
        self.assertTrue(1000<d.iloc[1]<1200)
    def test_h3_export(self):
        import h3
        from fibergrowth.geo import polygons
        cell=h3.latlng_to_cell(-7.5,110.8,8)
        result=polygons(pd.DataFrame({"h3_id":[cell],"rank_score":[np.nan]}))
        self.assertEqual(result["features"][0]["properties"]["h3_id"],cell)
        self.assertIsNone(result["features"][0]["properties"]["rank_score"])
        json.dumps(result,allow_nan=False)
    def test_fractional_raster_with_nodata(self):
        from rasterio.io import MemoryFile
        from rasterio.transform import from_origin
        from shapely.geometry import box
        from fibergrowth.ingest import raster_count
        with MemoryFile() as mem:
            with mem.open(driver="GTiff",height=1,width=2,count=1,dtype="float32",
                          crs="EPSG:4326",transform=from_origin(110,-7,0.01,0.01),nodata=-999) as ds:
                ds.write(np.array([[100.,-999.]],dtype="float32"),1)
                count,coverage=raster_count(ds,box(110.005,-7.01,110.015,-7))
                self.assertAlmostEqual(count,50,places=5)
                self.assertAlmostEqual(coverage,.5,places=5)
if __name__=="__main__":unittest.main()
