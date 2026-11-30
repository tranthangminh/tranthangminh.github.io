param([string[]]$Paths = @(), [switch]$NoPause)
# Fix SVG icons: Maya 2018/2019 (Qt 5.6) ignores the <style> CSS block that Illustrator writes into
# an SVG, so the icon draws black or empty. This moves every CSS class (and style="...") onto the
# elements as plain attributes (fill="..." stroke="..."), then removes the <style> block. The look
# stays the same in every Maya version.
# Double-click the .bat: every .svg under MayaTools\. Or drag .svg files / folders onto the .bat.
# Files without <style> or style="..." are left alone, so running it again changes nothing.
# Changed files are first copied to %TEMP%\FixSVG_<date_time>\.
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
if ($Paths.Count -eq 0) { $Paths = @(Join-Path $here "MayaTools") }

$files = @()
foreach ($p in $Paths) {
    if (Test-Path -LiteralPath $p -PathType Container) {
        $files += Get-ChildItem -LiteralPath $p -Recurse -Filter *.svg -File | Where-Object { $_.FullName -notmatch '\\_install_backup\\' }
    } elseif (Test-Path -LiteralPath $p) {
        $files += Get-Item -LiteralPath $p
    } else {
        Write-Host "[SKIP] not found: $p"
    }
}

function ConvertFrom-Decls([string]$text) {
    # "fill: none; stroke: #48aab5" -> ordered list of name/value
    $out = [ordered]@{}
    foreach ($d in ($text -split ';')) {
        $i = $d.IndexOf(':')
        if ($i -lt 1) { continue }
        $name = $d.Substring(0, $i).Trim().ToLower()
        $value = $d.Substring($i + 1).Trim()
        if ($value -match '^(-?[\d.]+)px$') { $value = $Matches[1] }      # 3px -> 3 (user units)
        if ($name) { $out[$name] = $value }
    }
    return $out
}

$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$bakRoot = Join-Path $env:TEMP "FixSVG_$stamp"
$fixed = 0; $already = 0; $failed = 0
foreach ($f in $files) {
    $raw = [IO.File]::ReadAllText($f.FullName)
    if ($raw -notmatch '<style' -and $raw -notmatch '\sstyle\s*=' -and $raw -notmatch '\sclass\s*=') {
        $already++
        continue
    }
    try {
        $doc = New-Object System.Xml.XmlDocument
        $doc.XmlResolver = $null
        $doc.PreserveWhitespace = $true
        $doc.LoadXml($raw)

        # 1. CSS rules from every <style>: ".st0, .st1 { ... }" -> class -> declarations
        $classes = @{}
        $styles = @($doc.GetElementsByTagName("style"))
        foreach ($st in $styles) {
            $css = [regex]::Replace($st.InnerText, '/\*.*?\*/', '', 'Singleline')
            foreach ($m in [regex]::Matches($css, '([^{}]+)\{([^{}]*)\}')) {
                $decls = ConvertFrom-Decls $m.Groups[2].Value
                foreach ($sel in ($m.Groups[1].Value -split ',')) {
                    $sel = $sel.Trim()
                    if ($sel -notmatch '^\.([\w-]+)$') { throw "CSS selector '$sel' is not a plain .class" }
                    $c = $Matches[1]
                    if (-not $classes.ContainsKey($c)) { $classes[$c] = [ordered]@{} }
                    foreach ($k in $decls.Keys) { $classes[$c][$k] = $decls[$k] }
                }
            }
        }

        # 2. every element: class rules, then its own style="...", become attributes
        foreach ($el in @($doc.SelectNodes("//*"))) {
            $props = [ordered]@{}
            $cls = $el.GetAttribute("class")
            if ($cls) {
                foreach ($c in ($cls -split '\s+')) {
                    if ($classes.ContainsKey($c)) { foreach ($k in $classes[$c].Keys) { $props[$k] = $classes[$c][$k] } }
                }
                $el.RemoveAttribute("class")
            }
            $own = $el.GetAttribute("style")
            if ($own) {
                $d = ConvertFrom-Decls $own
                foreach ($k in $d.Keys) { $props[$k] = $d[$k] }
                $el.RemoveAttribute("style")
            }
            foreach ($k in $props.Keys) { $el.SetAttribute($k, $props[$k]) }
        }

        # 3. drop the <style> blocks, and a <defs> left empty
        foreach ($st in $styles) {
            $parent = $st.ParentNode
            [void]$parent.RemoveChild($st)
            if ($parent.LocalName -eq "defs" -and $parent.SelectNodes("*").Count -eq 0) {
                [void]$parent.ParentNode.RemoveChild($parent)
            }
        }
        $text = $doc.OuterXml
        $text = [regex]::Replace($text, '(\r?\n[ \t]*){3,}', "`n")              # blank lines left by removed blocks

        $rel = $f.FullName
        if ($rel.StartsWith($here, [StringComparison]::OrdinalIgnoreCase)) { $rel = $rel.Substring($here.Length).TrimStart('\') } else { $rel = $f.Name }
        $bak = Join-Path $bakRoot $rel
        New-Item -ItemType Directory -Force (Split-Path $bak) | Out-Null
        Copy-Item -LiteralPath $f.FullName $bak
        [IO.File]::WriteAllText($f.FullName, $text, (New-Object System.Text.UTF8Encoding($false)))
        Write-Host "  FIXED    $rel"
        $fixed++
    } catch {
        Write-Host "  [ERROR]  $($f.FullName): $($_.Exception.Message)"
        $failed++
    }
}
Write-Host ""
Write-Host ("SVG: {0} fixed, {1} already fine, {2} failed." -f $fixed, $already, $failed)
if ($fixed) { Write-Host "Old files: $bakRoot" }
if (-not $NoPause) { Read-Host "Press Enter to close" | Out-Null }
if ($failed) { exit 1 }
exit 0
