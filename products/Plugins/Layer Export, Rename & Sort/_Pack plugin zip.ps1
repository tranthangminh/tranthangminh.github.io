# Pack plugin zip: Install.bat, README.md, the .ccx, the plugin folder shortcut and the "Layer Export, Rename & Sort by Max"
# folder -> "Layer Export, Rename & Sort by Max.zip" in this folder, replacing the old zip. Paths inside the zip match this
# folder, so Install.bat finds the plugin folder next to it after extracting.
# Left out: CHANGELOG.md, the _Pack scripts and the zip itself. The old zip is kept in %TEMP%\LayerXRSZip_backup first.
$ErrorActionPreference = 'Stop'
$src = $PSScriptRoot
$pluginFolder = 'Layer Export, Rename & Sort by Max'
$dest = Join-Path $src "$pluginFolder.zip"
$items = @('Install.bat', 'README.md', 'com.max.layerxrs_PS.ccx', 'Photoshop plugin folder.lnk', $pluginFolder)
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$tmp = "$dest.tmp"
if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp -Force }
$zip = [IO.Compression.ZipFile]::Open($tmp, [IO.Compression.ZipArchiveMode]::Create)
$count = 0
try {
    foreach ($it in $items) {
        $p = Join-Path $src $it
        if (-not (Test-Path -LiteralPath $p)) { throw "Missing: $p" }
        if (Test-Path -LiteralPath $p -PathType Leaf) {
            $files = @(Get-Item -LiteralPath $p)
        } else {
            $files = Get-ChildItem -LiteralPath $p -Recurse -File -Force
        }
        foreach ($f in $files) {
            $rel = $f.FullName.Substring($src.Length + 1).Replace('\', '/')
            [void][IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $f.FullName, $rel,
                [IO.Compression.CompressionLevel]::Optimal)
            $count++
        }
    }
} finally {
    $zip.Dispose()
}

if (Test-Path -LiteralPath $dest) {
    $bak = Join-Path $env:TEMP 'LayerXRSZip_backup'
    New-Item -ItemType Directory -Force $bak | Out-Null
    $name = $pluginFolder + '_' + (Get-Date -Format 'yyyyMMdd_HHmmss') + '.zip'
    Copy-Item -LiteralPath $dest (Join-Path $bak $name)
    Write-Host "Old zip kept: $(Join-Path $bak $name)"
}
Move-Item -LiteralPath $tmp $dest -Force
$mb = [math]::Round((Get-Item -LiteralPath $dest).Length / 1MB, 2)
Write-Host "Packed $count files ($mb MB) -> $dest"
