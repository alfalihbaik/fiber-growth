import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.transform import from_origin
from shapely.geometry import box, LineString
from streamlit.testing.v1 import AppTest

from fibergrowth.geo import network_distances, polygons
from fibergrowth.ingest import build, read_manifest
from fibergrowth.model import analyze, rank


def asset(x, y):
    return json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"name": "POP UJI"},
         "geometry": {"type": "Point", "coordinates": [x, y]}}]}).encode()


class Pilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        cls.aoi, cls.roads, cls.raster = [root / f for f in ('area.geojson', 'roads.geojson', 'count.tif')]
        region = box(110.6, -7.54, 110.64, -7.5)
        line = LineString([(110.6, -7.52), (110.64, -7.52)])
        gpd.GeoSeries([region], crs=4326).to_file(cls.aoi)
        gpd.GeoSeries([line, line], crs=4326).to_file(cls.roads)
        with rasterio.open(cls.raster, 'w', driver='GTiff', height=4, width=4, count=1,
                           dtype='float32', crs=4326, transform=from_origin(110.6,-7.5,.01,.01),
                           nodata=-999) as ds:
            ds.write(np.arange(16, dtype='float32').reshape(4,4), 1)
        cls.frame = build(cls.aoi, cls.raster, cls.raster, cls.roads)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_conservation_and_edge(self):
        df = self.frame
        self.assertTrue(df.h3_id.is_unique)
        self.assertAlmostEqual(df.population_est.sum(), 120, places=5)
        self.assertAlmostEqual(df.building_count_est.sum(), 120, places=5)
        self.assertTrue(4380 < df.road_length_m.sum() < 4460)
        edge = df.cell_fraction < .2
        self.assertTrue(edge.any())
        self.assertTrue(analyze(df).cells.loc[edge, 'cluster_id'].isna().all())
        pd.testing.assert_frame_equal(df, build(self.aoi, self.raster, self.raster, self.roads))

    def test_manifest_audit_requires_checksum(self):
        path = self.aoi.parent/'manifest.json'
        row = dict(source_url='test', license='test', version='1', approved=False,
                   sha256=hashlib.sha256(self.aoi.read_bytes()).hexdigest())
        path.write_text(json.dumps(dict(aoi=row)))
        with self.assertRaisesRegex(ValueError, 'approved'):
            read_manifest(path, dict(aoi=self.aoi))
        read_manifest(path, dict(aoi=self.aoi), audit=True)
        with self.assertRaisesRegex(ValueError, 'Checksum'):
            read_manifest(path, dict(aoi=self.roads), audit=True)

    def test_bad_assets(self):
        for raw in ['[]', '{}', 'invalid', '{"type":"FeatureCollection","features":[null]}']:
            with self.assertRaises(ValueError):
                network_distances(self.frame, raw)

    def test_two_assets_and_radius(self):
        cells = analyze(self.frame).cells
        first, last = cells.dropna(subset=['market_score']).index[[0,-1]]
        for idx in (first, last):
            d = network_distances(cells, asset(cells.lon[idx],cells.lat[idx]))
            self.assertEqual(rank(cells, d, 3000, 0).index[0],idx)
        d[first] = 3000
        d[last] = 3000.01
        result = rank(cells, d)
        self.assertEqual(result.loc[first,'network_score'], 0)
        self.assertTrue(pd.notna(result.loc[first,'rank']))
        self.assertTrue(pd.isna(result.loc[last,'rank']))
        json.dumps(polygons(result), allow_nan=False)

    def test_app_existing_and_filter(self):
        def upload(label, **kwargs):
            if label.startswith('CSV'):
                return io.BytesIO(self.frame.to_csv(index=False).encode())
            return io.BytesIO(asset(110.62, -7.52))
        with patch('streamlit.file_uploader', side_effect=upload):
            app = AppTest.from_file('app.py', default_timeout=30).run()
            self.assertEqual(len(app.tabs), 3)
            app.selectbox[0].select('Unggah CSV H3').run()
            app.radio[0].set_value('Existing-network').run()
            self.assertFalse(app.exception or app.error)
            self.assertEqual(len(app.get('download_button')), 3)
            full = app.dataframe[0].value
            self.assertTrue(full.distance_m.notna().all())
            app.multiselect[-1].set_value(['Prioritas survei']).run()
            self.assertFalse(app.exception or app.error)
            selected = app.dataframe[0].value
            self.assertEqual(selected.h3_id.tolist(), full[full.priority == 'Prioritas survei'].h3_id.tolist())

    def test_bundled_boyolali(self):
        app = AppTest.from_file('app.py', default_timeout=45).run()
        app.selectbox[0].select('Pilot Boyolali (H3)').run()
        self.assertFalse(app.exception or app.error)
        self.assertFalse(app.get('file_uploader'))
        self.assertEqual([m.value for m in app.metric], ['1787', '2', '803'])
        self.assertTrue(any('AUDIT' in w.value for w in app.warning))
        app.selectbox[0].select('Demo UAS (18 kecamatan)').run()
        self.assertEqual(app.metric[0].value, '18')
