[CmdletBinding()]
param(
    [string]$DataDirectory = (Join-Path $PSScriptRoot "..\..\routing-test-data"),
    [string]$Bounds = "1.49,42.48,1.53,42.52",
    [double]$BufferKm = 5,
    [string]$GraphBuildId = "andorra-test-20261230-valhalla-3.9.1",
    [string]$PbfUrl = "https://download.geofabrik.de/europe/andorra-latest.osm.pbf"
)

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$dataPath = [System.IO.Path]::GetFullPath($DataDirectory)
New-Item -ItemType Directory -Force -Path $dataPath | Out-Null

$pbfPath = Join-Path $dataPath "andorra-latest.osm.pbf"
if (-not (Test-Path $pbfPath) -or (Get-Item $pbfPath).Length -eq 0) {
    Write-Host "Downloading a small OSM test extract..."
    Invoke-WebRequest -Uri $PbfUrl -OutFile $pbfPath
}

Write-Host "Pulling Valhalla Core 3.9.1..."
docker pull ghcr.io/valhalla/valhalla:3.9.1
if ($LASTEXITCODE -ne 0) { throw "Docker image download failed." }

$repoMount = "type=bind,source=$repoRoot,target=/workspace,readonly"
$dataMount = "type=bind,source=$dataPath,target=/data"
$dockerArgs = @(
    "run", "--rm",
    "--mount", $repoMount,
    "--mount", $dataMount,
    "--env", "BOUNDS=$Bounds",
    "--env", "BUFFER_KM=$BufferKm",
    "--env", "GRAPH_BUILD_ID=$GraphBuildId",
    "--env", "VALHALLA_VERSION=3.9.1",
    "--entrypoint", "sh",
    "ghcr.io/valhalla/valhalla:3.9.1",
    "/workspace/scripts/build-test-graph.sh"
)
Write-Host "Building master graph and extracting the selected rectangle..."
& docker @dockerArgs

if ($LASTEXITCODE -ne 0) { throw "Valhalla graph build/extraction failed. Review the Docker output above." }

Write-Host ""
Write-Host "Test package created:"
Write-Host (Join-Path $dataPath "routing-extract.tar")
Write-Host (Join-Path $dataPath "routing-extract.tar.manifest.json")
