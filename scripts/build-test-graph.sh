#!/bin/sh
set -eu

: "\${BOUNDS:?Set BOUNDS as west,south,east,north}"
: "\${BUFFER_KM:=5}"
: "\${GRAPH_BUILD_ID:=andorra-test-20261230-valhalla-3.9.1}"
: "\${VALHALLA_VERSION:=3.9.1}"

PBF=/data/andorra-latest.osm.pbf
MASTER=/data/master-graph
TILES="$MASTER/tiles"
CONFIG="$MASTER/valhalla.json"
MASTER_TAR="$MASTER/master-tiles.tar"
EXTRACT=/data/routing-extract.tar

if [ ! -s "$PBF" ]; then
  echo "Missing OSM PBF: $PBF" >&2
  exit 2
fi

rm -rf "$MASTER"
mkdir -p "$TILES"

valhalla_build_config \
  --mjolnir-tile-dir "$TILES" \
  --mjolnir-tile-extract "$MASTER_TAR" \
  --mjolnir-timezone "$TILES/timezones.sqlite" \
  --mjolnir-admin "$TILES/admins.sqlite" > "$CONFIG"

valhalla_build_timezones > "$TILES/timezones.sqlite"
valhalla_build_admins -c "$CONFIG" "$PBF"
valhalla_build_tiles -c "$CONFIG" "$PBF"
valhalla_build_extract -c "$CONFIG" --overwrite -v

python3 /workspace/scripts/create-routing-extract.py \
  --config "$CONFIG" \
  --bounds="$BOUNDS" \
  --buffer-km "$BUFFER_KM" \
  --graph-build-id "$GRAPH_BUILD_ID" \
  --valhalla-version "$VALHALLA_VERSION" \
  --output "$EXTRACT"

echo "SUCCESS: bounded Valhalla extract created."
echo "Archive: $EXTRACT"
echo "Manifest: $EXTRACT.manifest.json"
