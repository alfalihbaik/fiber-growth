"""Alternative building source for QA only. Count each mapped building once."""
import json
import geopandas as gpd
import shapely
from prepare import raw, digest


def main():
    region = gpd.read_file(raw/'boyolali.geojson').geometry.iloc[0]
    shapely.prepare(region)
    frame = gpd.read_file(raw/'structures.geojsonl', bbox=region.bounds,
                          columns=['@type', '@id', 'building', 'building:part'])
    frame = frame[~frame.building.isin(['no','construction','demolished','ruins']) &
                  frame.building.notna()]
    if 'building:part' in frame:
        frame = frame[frame['building:part'].fillna('no') == 'no']
    invalid = int((~frame.is_valid).sum())
    frame = frame[frame.is_valid & ~frame.is_empty].copy()
    before = len(frame)
    frame.geometry = frame.normalize()
    frame = frame.drop_duplicates(['@type','@id']).drop_duplicates('geometry')
    print('invalid', invalid, 'duplicates', before-len(frame))
    frame.geometry = frame.representative_point()
    frame = frame[shapely.covers(region, frame.geometry.array)]
    out = raw/'building_points.geojson'
    frame[['building','geometry']].to_file(out)
    print('inside',len(frame))
    data = json.loads((raw/'manifest.draft.json').read_text())
    data['buildings'] = dict(data['aoi'], sha256=digest(out), method='osm_point_on_surface')
    (raw/'manifest.osm.json').write_text(json.dumps(data, indent=2))


if __name__ == '__main__':
    main()
