#!/bin/sh
# Run from repository root on a fresh data/raw directory.
set -eu
mkdir -p data/raw
pbf=$(realpath "$1")
cd data/raw
osmium fileinfo "$pbf" > osm-header.txt
shasum -a 256 "$pbf" | cut -d' ' -f1 > osm.sha256
osmium getid -r "$pbf" r9687052 -o boundary.osm.pbf
osmium export boundary.osm.pbf -a type,id -f geojson -o boundary.json
osmium extract -b 110.35,-7.75,111,-7.05 "$pbf" -o region.osm.pbf
osmium tags-filter region.osm.pbf w/highway=primary,secondary,tertiary,unclassified,residential,living_street,primary_link,secondary_link,tertiary_link -o ways.osm.pbf
osmium export ways.osm.pbf --geometry-types=linestring -f geojsonseq -o ways.geojsonl
osmium tags-filter region.osm.pbf wr/building -o structures.osm.pbf
osmium export structures.osm.pbf --geometry-types=polygon -a type,id -f geojsonseq -o structures.geojsonl
