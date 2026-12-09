# Pack Maya Tools zip: maya_YEAR, MayaTools, "Drag this into Maya to Install.mel" and "Install all
# scripts.bat" (plus Install.bat and _install_paths.ps1, which the bat calls) -> ..\Maya Tools.zip, next to this
# folder, replacing the old zip. The old zip is kept in %TEMP%\MayaToolsZip_backup first.
# Left out: __pycache__ / .pyc, and MAX_Collections\ShortcutMaster\Data (a user's own shortcuts).
$ErrorActionPreference = 'Stop'
$src = $PSScriptRoot
$dest = Join-Path (Split-Path $src -Parent) 'Maya Tools.zip'
$items = @('maya_YEAR', 'MayaTools', 'Drag this into Maya to Install.mel', 'Install all scripts.bat', 'Install.bat', '_install_paths.ps1')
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
            $files = Get-ChildItem -LiteralPath $p -Recurse -File -Force | Where-Object {
                $_.FullName -notmatch '\\__pycache__\\' -and $_.Extension -ne '.pyc' -and
                $_.FullName -notmatch '\\ShortcutMaster\\Data\\' }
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
    $bak = Join-Path $env:TEMP 'MayaToolsZip_backup'
    New-Item -ItemType Directory -Force $bak | Out-Null
    $name = 'Maya Tools_' + (Get-Date -Format 'yyyyMMdd_HHmmss') + '.zip'
    Copy-Item -LiteralPath $dest (Join-Path $bak $name)
    Write-Host "Old zip kept: $(Join-Path $bak $name)"
}
Move-Item -LiteralPath $tmp $dest -Force
$mb = [math]::Round((Get-Item -LiteralPath $dest).Length / 1MB, 1)
Write-Host "Packed $count files ($mb MB) -> $dest"
