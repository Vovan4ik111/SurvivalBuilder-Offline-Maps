#!/usr/bin/env python3
"""Create a bounded Valhalla tile extract from one compatible master graph.

The master graph must already have been built with valhalla_build_tiles.
This script does not build OSM data; it extracts the required graph tiles and
adds a manifest so the app can verify exactly what it installed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import subprocess
import tarfile
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def parse_bounds(value: str) -> dict[str, float]:
    try:
        west, south, east, north = (float(part.strip()) for part in value.split(","))
    except (TypeError, ValueError) as exc:
        raise argparse.ArgumentTypeError(
            "Bounds must be west,south,east,north in WGS84 degrees."
        ) from exc
    if not all(math.isfinite(v) for v in (west, south, east, north)):
        raise argparse.ArgumentTypeError("Bounds must be finite numbers.")
    if not (-180 <= west < east <= 180 and -90 <= south < north <= 90):
        raise argparse.ArgumentTypeError("Invalid WGS84 bounds or antimeridian-crossing area.")
    if east - west > 180:
        raise argparse.ArgumentTypeError("Areas wider than 180 degrees are not supported.")
    return {"west": west, "south": south, "east": east, "north": north}


def expand_bounds(bounds: dict[str, float], buffer_km: float) -> dict[str, float]:
    """Expand by an approximate metric buffer; reject polar/antimeridian overflow."""
    max_abs_lat = max(abs(bounds["south"]), abs(bounds["north"]))
    lat_delta = buffer_km / 110.574
    cos_lat = math.cos(math.radians(max_abs_lat))
    if abs(cos_lat) < 0.05:
        raise ValueError("A metric longitude buffer is unstable near the poles.")
    lon_delta = buffer_km / (111.320 * abs(cos_lat))
    expanded = {
        "west": bounds["west"] - lon_delta,
        "south": max(-90.0, bounds["south"] - lat_delta),
        "east": bounds["east"] + lon_delta,
        "north": min(90.0, bounds["north"] + lat_delta),
    }
    if expanded["west"] < -180 or expanded["east"] > 180:
        raise ValueError("Buffer crosses the antimeridian; split the area before extraction.")
    return expanded


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", required=True, type=Path,
                        help="Valhalla config pointing to the master tile_dir or tile_extract.")
    parser.add_argument("--bounds", required=True, type=parse_bounds,
                        help="User rectangle: west,south,east,north.")
    parser.add_argument("--buffer-km", required=True, type=float,
                        help="Explicit routing safety buffer in kilometres; must be validated by tests.")
    parser.add_argument("--graph-build-id", required=True,
                        help="Immutable ID shared by every package extracted from this master graph.")
    parser.add_argument("--valhalla-version", required=True,
                        help="Exact Valhalla core version used by both the builder and mobile runtime.")
    parser.add_argument("--output", required=True, type=Path, help="Output Valhalla .tar extract.")
    parser.add_argument("--manifest", type=Path,
                        help="Manifest path (default: OUTPUT.manifest.json).")
    parser.add_argument("--dry-run", action="store_true",
                        help="Validate inputs and print the extraction plan without running Valhalla.")
    args = parser.parse_args()

    if not math.isfinite(args.buffer_km) or not 0 < args.buffer_km <= 1000:
        parser.error("--buffer-km must be greater than 0 and no more than 1000.")
    if not args.graph_build_id.strip():
        parser.error("--graph-build-id cannot be empty.")
    if not args.valhalla_version.strip():
        parser.error("--valhalla-version cannot be empty.")
    if not args.config.is_file():
        parser.error(f"Config file does not exist: {args.config}")

    try:
        config = json.loads(args.config.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        parser.error(f"Cannot read Valhalla config: {exc}")

    mjolnir = config.get("mjolnir", {})
    source_tar = Path(mjolnir["tile_extract"]) if isinstance(mjolnir.get("tile_extract"), str) and mjolnir["tile_extract"].strip() else None
    source_dir = Path(mjolnir["tile_dir"]) if isinstance(mjolnir.get("tile_dir"), str) and mjolnir["tile_dir"].strip() else None
    use_source_tar = bool(source_tar and source_tar.is_file())
    use_source_dir = bool(source_dir and source_dir.is_dir())
    if not use_source_tar and not use_source_dir:
        parser.error("Config must point to an existing master mjolnir.tile_extract TAR or mjolnir.tile_dir directory.")

    output = args.output.resolve()
    if use_source_tar and output == source_tar.resolve():
        parser.error("Output must not overwrite the master graph extract.")
    if use_source_dir and (output == source_dir.resolve() or source_dir.resolve() in output.parents):
        parser.error("Output must be outside the master graph directory.")

    try:
        graph_bounds = expand_bounds(args.bounds, args.buffer_km)
    except ValueError as exc:
        parser.error(str(exc))

    plan = {
        "sourceGraphBuildId": args.graph_build_id,
        "valhallaVersion": args.valhalla_version,
        "requestedBounds": args.bounds,
        "routingBounds": graph_bounds,
        "bufferKm": args.buffer_km,
        "output": str(output),
    }
    print(json.dumps(plan, indent=2))

    if args.dry_run:
        return 0

    output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        "valhalla_build_extract",
        "--bbox",
        ",".join(str(graph_bounds[key]) for key in ("west", "south", "east", "north")),
        "--overwrite",
        "-v",
    ]
    temp_config_path = None
    try:
        if use_source_tar:
            # With --extract-tar, Valhalla reads the existing TAR from mjolnir.tile_extract.
            command.extend(["--config", str(args.config.resolve()), "--extract-tar", str(output)])
        else:
            # Without --extract-tar, Valhalla reads mjolnir.tile_dir and writes to mjolnir.tile_extract.
            # Use a temporary config so the user's master config is never modified.
            extract_config = json.loads(json.dumps(config))
            extract_config.setdefault("mjolnir", {})["tile_extract"] = str(output)
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                suffix=".json",
                prefix=".valhalla-extract-",
                dir=args.config.resolve().parent,
                delete=False,
            ) as temp_config:
                json.dump(extract_config, temp_config)
                temp_config_path = Path(temp_config.name)
            command.extend(["--config", str(temp_config_path)])
        subprocess.run(command, check=True)
    finally:
        if temp_config_path and temp_config_path.exists():
            temp_config_path.unlink()

    if not output.is_file() or output.stat().st_size == 0:
        raise RuntimeError("Valhalla did not create a non-empty tile extract.")

    with tarfile.open(output, "r:") as archive:
        members = archive.getmembers()
        names = [member.name for member in members]
        graph_tiles = sorted(name for name in names if name.endswith(".gph"))
        if "index.bin" not in names or not graph_tiles:
            raise RuntimeError("Extract is missing index.bin or graph tiles.")
        if any(name.startswith("/") or ".." in Path(name).parts for name in names):
            raise RuntimeError("Extract contains an unsafe archive path.")

    manifest_path = args.manifest or output.with_suffix(output.suffix + ".manifest.json")
    manifest = {
        "schemaVersion": 1,
        "engine": "valhalla",
        "format": "valhalla-tile-extract-tar",
        "graphBuildId": args.graph_build_id,
        "valhallaVersion": args.valhalla_version,
        "requestedBounds": args.bounds,
        "routingBounds": graph_bounds,
        "bufferKm": args.buffer_km,
        "tileCount": len(graph_tiles),
        "tilePaths": graph_tiles,
        "sizeBytes": output.stat().st_size,
        "sha256": sha256_file(output),
        "generatedAt": datetime.now(timezone.utc).isoformat(),
    }
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "result": "created",
        "archive": str(output),
        "manifest": str(manifest_path),
        "tileCount": len(graph_tiles),
        "sizeBytes": manifest["sizeBytes"],
        "sha256": manifest["sha256"],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
