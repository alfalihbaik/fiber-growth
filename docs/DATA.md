# Data readiness — pilot Boyolali

Do not use the 18-row Kecamatan sample for business recommendations. It is demo only.
The H3 pipeline takes local inputs and does not fabricate missing data. Obtain and audit:

| Input | Source | File |
|---|---|---|
| Population count | https://hub.worldpop.org/geodata/summary?id=73823 (2025 estimate, R2025A alpha) | GeoTIFF count, not density |
| Building count | https://hub.worldpop.org/geodata/summary?id=67668 (buildings_count_BCB) | GeoTIFF count |
| Roads | https://download.geofabrik.de/asia/indonesia/java/ (extract road layer to Boyolali using QGIS / osmium) | GeoPackage or GeoJSON line layer, public relevant roads |
| AOI | https://www.geoboundaries.org/api/current/gbOpen/IDN/ADM2/ (verify availability, metadata and license; select Boyolali) | GeoJSON polygon |
| BPS comparison | https://boyolalikab.bps.go.id/id/publication/2026/02/27/352c54409f949a19a95052ec/kabupaten-boyolali-dalam-angka-2026.html | manual QC of total population, reference year |

Pin exact releases and check redistribution/commercial rights. OSM attribution and ODbL apply; WorldPop and boundary licenses must be confirmed for the exact release. The original Ookla notebook is kept for academic reference only; its open data is noncommercial and is **not** required or read by this application. BPS aggregate data is context, not measurement per hexagon.

## Prepare and run

1. Download files outside the app, clip the road layer to a region covering the AOI, inspect alignment and completeness in QGIS. Do not use road count as an estimate of cable length.
2. Create `data/raw/manifest.json`, keyed by aoi, population, buildings, roads. Each entry needs source_url, version, license, sha256 and approved (true only after scope/license/coverage review). Use `shasum -a 256 FILE` on Mac or `sha256sum FILE` on Linux.
3. Execute:

```sh
python -m fibergrowth.ingest --aoi data/raw/boyolali.geojson \
  --population data/raw/population.tif --buildings data/raw/buildings.tif \
  --roads data/raw/roads.gpkg --manifest data/raw/manifest.json \
  --output data/processed/boyolali.csv
```

4. Review accompanying .qa.json. Compare population totals to BPS and independent AOI raster sum, inspect at least 30 cells (urban/rural/edge), check source nodata and road coverage. Raster fractional allocation is an approximation within each pixel. Building counts are not homepass. Coverage is the valid fraction of raster area; road absence must be verified against the raw map. The script does not assert that roads are complete.
5. Upload CSV with demo turned off. At least three valid distinct areas must be present. Upload WGS84 GeoJSON of eligible network assets for existing-network mode.

Only GeoJSON network upload is supported initially; convert KMZ/KML via QGIS. Full H3 polygons are displayed/exported; metrics use clipped AOI and edge fraction, so boundary cells represent only their AOI intersection. Do not publish unverified datasets. No customer personal data necessary.

Status: [Pilot Boyolali](PILOT.md) memakai WorldPop dan OSM untuk audit lokal. BCB ditolak karena seluruh potongan bernilai nol. Belum disetujui untuk operasional.
