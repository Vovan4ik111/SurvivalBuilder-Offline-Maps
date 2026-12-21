const fs = require('node:fs');
const crypto = require('node:crypto');

const [boundaryPath, archivePath, outputPath] = process.argv.slice(2);
if (!boundaryPath || !archivePath || !outputPath) {
  throw new Error('Usage: create-package-entry.cjs BOUNDARY.geojson ARCHIVE.pmtiles OUTPUT.json');
}

function getCoverage(document) {
  if (!document || typeof document !== 'object') throw new Error('Invalid boundary GeoJSON.');
  if (document.type === 'Feature') return getCoverage(document.geometry);
  if (document.type === 'FeatureCollection') {
    if (!Array.isArray(document.features) || document.features.length !== 1) {
      throw new Error('Expected exactly one official CMA feature.');
    }
    return getCoverage(document.features[0].geometry);
  }
  if (document.type === 'Polygon' || document.type === 'MultiPolygon') return document;
  throw new Error('Boundary must be Polygon or MultiPolygon GeoJSON.');
}

function collectPositions(value, result) {
  if (!Array.isArray(value)) return;
  if (value.length >= 2 && typeof value[0] === 'number' && typeof value[1] === 'number') {
    result.push([value[0], value[1]]);
    return;
  }
  for (const child of value) collectPositions(child, result);
}

const document = JSON.parse(fs.readFileSync(boundaryPath, 'utf8'));
const coverage = getCoverage(document);
const positions = [];
collectPositions(coverage.coordinates, positions);
if (positions.length < 4) throw new Error('Boundary has too few coordinates.');

let west = 180, south = 90, east = -180, north = -90;
for (const [lon, lat] of positions) {
  if (!Number.isFinite(lon) || !Number.isFinite(lat) || lon < -180 || lon > 180 || lat < -90 || lat > 90) {
    throw new Error('Boundary contains invalid WGS84 coordinates.');
  }
  west = Math.min(west, lon); south = Math.min(south, lat);
  east = Math.max(east, lon); north = Math.max(north, lat);
}
if (east - west > 180 || south >= north) throw new Error('Boundary bounds are invalid.');

const archive = fs.readFileSync(archivePath);
if (archive.length < 127 || archive.toString('ascii', 0, 7) !== 'PMTiles' || archive[7] !== 3) {
  throw new Error('Archive is not a PMTiles v3 file.');
}
const view = new DataView(archive.buffer, archive.byteOffset, 127);
const minZoom = archive[100], maxZoom = archive[101];
if (minZoom > maxZoom || maxZoom > 22 || archive[99] !== 1) {
  throw new Error('PMTiles archive must contain valid vector tiles and zoom metadata.');
}
const ranges = [8, 24, 40, 56].map(offset => ({
  start: Number(view.getBigUint64(offset, true)),
  length: Number(view.getBigUint64(offset + 8, true)),
}));
if (ranges[0].length <= 0 || ranges[3].length <= 0 ||
    ranges.some(range => range.length > 0 && (range.start < 127 || range.start + range.length > archive.length))) {
  throw new Error('PMTiles section offsets are invalid.');
}

const env = process.env;
const required = ['PACKAGE_VERSION', 'DOWNLOAD_URL', 'SOURCE_DATE'];
for (const key of required) if (!env[key]) throw new Error('Missing environment variable ' + key);

const entry = {
  id: 'ca-montreal-metro',
  countryCode: 'CA',
  regionCode: 'CA-QC-MTL',
  coverageLevel: 'metro',
  name: { ru: 'Монреаль и окрестности', en: 'Montréal and surrounding area', fr: 'Montréal et ses environs' },
  bounds: { west, south, east, north },
  coverage,
  version: env.PACKAGE_VERSION,
  format: 'pmtiles-v3',
  sizeBytes: archive.length,
  sha256: crypto.createHash('sha256').update(archive).digest('hex'),
  downloadUrl: env.DOWNLOAD_URL,
  minZoom,
  maxZoom,
  sourceName: 'Protomaps daily basemap; Statistics Canada 2021 Census CMA boundary (CMAUID 462)',
  license: 'OpenStreetMap-derived basemap: ODbL-1.0; Statistics Canada boundary: Open Government Licence - Canada',
  attribution: '© OpenStreetMap contributors; Protomaps; Statistics Canada, 2021 Census Digital Boundary Files',
};

fs.writeFileSync(outputPath, JSON.stringify(entry, null, 2) + '\n');
console.log(JSON.stringify({ id: entry.id, version: entry.version, sizeBytes: entry.sizeBytes, sha256: entry.sha256, minZoom, maxZoom, bounds: entry.bounds }, null, 2));
