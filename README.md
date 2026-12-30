# ReadyNow Offline Maps

Public data and package-distribution repository for ReadyNow / SurvivalBuilder offline map assets.

The application source remains in `Vovan4ik111/SurvivalBuilder`.

## Product direction

Offline map downloads are selected by the user with the existing draggable rectangular area in the app. The rectangle can be positioned from the current GPS location or moved after searching for a place. This repository must not impose a city, province, country, or fixed pilot-region catalogue.

Visual map data and routing data are different assets:

- Visual map packages allow the map to render offline.
- Routing graph packages allow an on-device routing engine to calculate routes offline.

A visual map package must never be presented as proof of offline routing coverage.

## Global package requirements

Any future downloadable package must be generated from the selected geographic bounds (with an appropriate routing buffer), be versioned, and include:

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
