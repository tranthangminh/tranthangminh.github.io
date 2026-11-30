param([string]$Src, [string]$Dst, [string]$Maya, [string]$Year)
# Used by Install.bat after it copies maya_YEAR\prefs (or prefs\shelves) into <maya>\<year>.
# Maya writes full paths into the prefs it saves, e.g. a shelf icon
#   -image "C:/Users/Max/OneDrive/Documents/maya/scripts/MayaTools/icons/UnhideAll.png"
#   -image "C:/Users/Max/OneDrive/Documents/maya/2027/scripts/HardSurface_Tool/Icons/x.png"
# On another PC (other user name, Documents not on OneDrive, other Maya version) the path is wrong
# and the icon / script is not found. For every .mel file that came from $Src, the copy in $Dst gets:
#   <drive>:/Users/<anyone>/[OneDrive.../]Documents/maya/  ->  this PC's maya folder
#   <this maya folder>/20xx/                                ->  <this maya folder>/<Year>/
# Prints one line: how many lines were changed. Bytes and line endings are kept (Latin-1 in/out).
$ErrorActionPreference = "Stop"
$mayaFwd = ($Maya -replace '\\', '/').TrimEnd('/')
$enc = [Text.Encoding]::GetEncoding(28591)
$anyDocs = New-Object regex '(?i)[A-Z]:/Users/[^/"\r\n]+/(?:OneDrive[^/"\r\n]*/)?Documents/maya(?=[/\\])'
$oldYear = New-Object regex ('(?i)(' + [regex]::Escape($mayaFwd) + '/)20\d\d/')
$changed = 0; $files = 0
foreach ($f in Get-ChildItem -LiteralPath $Src -Recurse -Filter *.mel -File) {
    $target = Join-Path $Dst $f.FullName.Substring($Src.TrimEnd('\').Length).TrimStart('\')
    if (-not (Test-Path -LiteralPath $target)) { continue }
    $text = [IO.File]::ReadAllText($target, $enc)
    $new = $anyDocs.Replace($text, $mayaFwd.Replace('$', '$$'))
    $new = $oldYear.Replace($new, '${1}' + $Year + '/')
    if ($new -ne $text) {
        [IO.File]::WriteAllText($target, $new, $enc)
        $files++
        $a = $text -split "`n"; $b = $new -split "`n"
        for ($i = 0; $i -lt $a.Count; $i++) { if ($a[$i] -ne $b[$i]) { $changed++ } }
    }
}
if ($changed) { "  (paths set to this PC: $changed lines in $files file(s))" } else { "" }
