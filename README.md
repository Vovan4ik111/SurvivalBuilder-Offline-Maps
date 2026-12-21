# ReadyNow Offline Maps

Public data repository for the ReadyNow / SurvivalBuilder offline map catalogue and downloadable regional PMTiles packages.

The application source code remains in the private `Vovan4ik111/SurvivalBuilder` repository. This repository contains map data and the public catalogue only.

## First supported region

- **Montréal Census Metropolitan Area (CMA), Québec, Canada**
- Boundary source: Statistics Canada, 2021 Census Digital Boundary Files, CMA layer, CMAUID `462`.
- Boundary service: [Statistics Canada 2021 Digital Boundary Files](https://geo.statcan.gc.ca/geo_wa/rest/services/2021/Digital_boundary_files/MapServer/6)
- Dataset catalogue: [Statistics Canada, 2021 Census Boundary Files](https://www150.statcan.gc.ca/n1/en/catalogue/98260002)
- Boundary licence: [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada)

The official CMA boundary is a reproducible starting point for the Montréal metropolitan package. It is not a claim that every nearby community or practical travel destination is included.

## Catalogue

The app reads [catalogue.json](./catalogue.json). It intentionally starts empty. A package is added only after a successful build, archive validation, and publication.

## Build a regional package

Use **Actions → Build Montréal offline map → Run workflow**.

The workflow:
1. Downloads the official Statistics Canada CMA boundary as WGS84 GeoJSON and verifies that it is CMAUID `462`.
2. Extracts the selected Protomaps daily basemap into a regional PMTiles v3 archive.
3. Verifies the archive, computes its SHA-256 and generates app-compatible package metadata.
4. Publishes the archive as a GitHub Release asset and updates `catalogue.json`.

No Cloudflare R2 bucket, paid hosting, API key, or paid service is required.

## Data licensing and attribution

- Basemap: © OpenStreetMap contributors; Protomaps. OpenStreetMap-derived data is distributed under the Open Database License (ODbL). See [OpenStreetMap Copyright and License](https://www.openstreetmap.org/copyright) and [Protomaps](https://protomaps.com/).
- Montréal boundary: Statistics Canada, 2021 Census Digital Boundary Files, under the Open Government Licence – Canada.
- The generated catalogue records the source and attribution for each package.

Do not remove attribution from the app or redistributed data.

## Delivery limitations

GitHub Releases are used as a no-cost public distribution starting point, not as a guaranteed unlimited-bandwidth CDN. Large downloads can be subject to GitHub limits or policy changes. Before treating this as production infrastructure, verify a real package download on the target Android/iOS build and monitor download reliability.

The app downloads a package as a file and then uses it locally. It does not stream PMTiles from GitHub while rendering the map.
