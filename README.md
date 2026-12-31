# ReadyNow Offline Maps

Public data and package-distribution repository for ReadyNow / SurvivalBuilder offline map assets.

The application source remains in `Vovan4ik111/SurvivalBuilder`.

## Product direction

Offline map downloads are selected by the user with the existing draggable rectangular area in the app. The rectangle can be positioned from the current GPS location or moved after searching for a place. This repository must not impose a city, province, country, or fixed pilot-region catalogue.

Visual map data and routing data are different assets:

- Visual map packages allow the map to render offline.
- Routing graph packages allow an on-device routing engine to calculate routes offline.

A visual map package must never be presented as proof of offline routing coverage.

## Routing graph extraction prototype

`scripts/create-routing-extract.py` is the first packaging prototype. It takes the user's WGS84 rectangle, expands it by an explicitly supplied buffer, and calls Valhalla's own `valhalla_build_extract` against an already-built master graph. The result is a native Valhalla tile-extract TAR plus a JSON manifest containing the exact bounds, graph-build ID, exact Valhalla core version, tile list, byte size and SHA-256 checksum.

Example:

```bash
python3 scripts/create-routing-extract.py \
  --config /data/valhalla/valhalla.json \
  --bounds=10.0,45.0,10.5,45.5 \
  --buffer-km 20 \
  --graph-build-id osm-2026-12-30-valhalla-build-1 \
  --valhalla-version 3.9.1 \
  --output /data/packages/test-routing.tar
```

Validate the arguments and computed bounds without invoking Valhalla:

```bash
python3 scripts/create-routing-extract.py \
  --config /data/valhalla/valhalla.json \
  --bounds 10.0,45.0,10.5,45.5 \
  --buffer-km 20 \
  --graph-build-id osm-2026-12-30-valhalla-build-1 \
  --valhalla-version 3.9.1 \
  --output /data/packages/test-routing.tar \
  --dry-run
```

Requirements and limitations:

- The config must point to an existing master `mjolnir.tile_dir` directory or `mjolnir.tile_extract` TAR, built from OSM data with the matching Valhalla core version. When using `tile_dir`, the script writes a temporary config with the output TAR path and leaves the master config unchanged. When using an existing `tile_extract` TAR as source, it uses Valhalla's `--extract-tar` mode.
- Every extract intended to be combined must come from the same immutable graph build. Do not mix tiles from different builds.
- The buffer is currently an explicit test parameter, not a proven guarantee for every route. Its safe value must be established by route tests, especially near package edges.
- The script packages graph tiles only. It does not build the master graph, host/download packages, install them in the app, or prove mobile routing.
- This prototype extracts tiles whose tile bounds intersect the expanded rectangle. The application must still validate endpoint coverage and route behavior before declaring an area offline-routing-ready.

## Build a real test extract on Windows

Prerequisites: Docker Desktop running with Linux containers and Windows PowerShell 5.1 or newer.

From the cloned repository root, run:

```powershell
.\scripts\test-routing-extract.ps1
```

The helper downloads a small Andorra OSM extract, pulls the pinned `ghcr.io/valhalla/valhalla:3.9.1` image, builds a temporary master graph, and extracts the default test rectangle with a 5 km buffer. It writes the output outside the repository to `routing-test-data/routing-extract.tar` and its manifest. The test area is only a build fixture; the production design remains arbitrary global bounds.

You can change the rectangle and buffer without editing the script:

```powershell
.\scripts\test-routing-extract.ps1 -Bounds "1.49,42.48,1.53,42.52" -BufferKm 5
```

This validates graph generation and bbox packaging, not yet the Android/iOS offline route. The resulting TAR must still be loaded by the native app and tested with network disabled.

## Global package requirements

Any future downloadable package must be generated from the selected geographic bounds (with a validated routing buffer), be versioned, and include:

- geographic coverage and bounds;
- data source, licence and attribution;
- package format and compatible engine/version;
- archive size and SHA-256 checksum;
- generation timestamp and source-data timestamp.

The package pipeline must support arbitrary supported geographic bounds worldwide rather than a hard-coded city or region. Do not publish a regional package until the global generation and validation pipeline is defined.

## Current catalogue

`catalogue.json` intentionally contains no regional pilot packages. It is not evidence that arbitrary-area offline routing is already implemented.

## Constraints

Do not require a paid API, paid server, account, or always-on backend for the first release. Any proposed static distribution or public data source must be checked against its licence, usage limits, reliability and realistic download sizes before adoption.

Preserve the app's existing rectangle-based area-selection UX. Do not add a second area-selection flow or duplicate GPS/search functionality.
