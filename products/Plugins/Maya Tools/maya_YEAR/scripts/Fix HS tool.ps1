# Fix HS tool.ps1 - patches the HardSurface Tool set (HardSurface_Tool, Check_Tools, Model_Tools,
# Normal_Tools, UV_Tools, BakeSet_Tools) as it comes from the server, so it still runs when the
# server can't be reached and when Documents is on OneDrive. Run through "Fix HS tool.bat".
#
# Where: every <maya>\<year>\scripts that holds HardSurface_Tool (<maya> = MAYA_APP_DIR, else
# <Documents>\maya), or the scripts folder given as the argument (drag a folder onto the .bat).
# Each fix is a rule: applied once, skipped when already there, reported (and skipped) when the code
# it looks for is not found - the server code may change. Changed files are first copied to
# <scripts>\..\_install_backup\<date_time>\scripts\, and their old .pyc next to them is removed.
# Files are read and written byte for byte (Latin-1), line endings kept.
param([string]$Target = "", [switch]$NoPause)

$ErrorActionPreference = "Stop"
$stamp = Get-Date -Format "yyyyMMdd_HHmmss"
$latin = [Text.Encoding]::GetEncoding(28591)

# ---------------------------------------------------------------------------------------------- rules
# path: os.path.expanduser("~") + "/maya/<ver>/..." (+ "/Documents/maya/..." for 2023+) is wrong when
# Documents is moved (OneDrive): Maya's own folders instead (cmds.internalVar)
function Fix-Paths([string]$t) {
    $t = [regex]::Replace($t, '(?m)^[ \t]*if int\((?:cmds|mc)\.about\(version=True\)\) >= 2023:[ \t]*\n(?:[ \t]+\w+ = os\.path\.expanduser\("~"\)\.replace\("\\\\", "/"\) \+ "/Documents/maya/"[^\n]*\n)+', '')
    return [regex]::Replace($t, '(?m)^(?<i>[ \t]*)(?<v>\w+) = os\.path\.expanduser\("~"\)\.replace\("\\\\", "/"\) \+ "/maya/" \+ str\((?<m>cmds|mc)\.about\(version=True\)\) ?\+ ?"/(?<kind>scripts|prefs)(?<rest>[^"]*)"[ \t]*$', {
        param($x)
        $i = $x.Groups['i'].Value; $m = $x.Groups['m'].Value
        $dir = $(if ($x.Groups['kind'].Value -eq 'prefs') { 'userPrefDir' } else { 'userScriptDir' })
        $rest = $x.Groups['rest'].Value
        $val = $(if ($rest -eq '') { "$m.internalVar($dir=True).rstrip(`"/`")" } else { "$m.internalVar($dir=True) + `"$($rest.TrimStart('/'))`"" })
        "$i# MAXFIX: Maya's own user folder, right even when Documents is on OneDrive`n$i$($x.Groups['v'].Value) = $val"
    })
}

function Get-Ask([string]$ind, [string]$unit, [string]$var, [string]$tag) {
    # with the server helper in the file: ask it first (quick check, cached answer, no 40 s wait)
    if (-not $script:hasHelper) { return '' }
    return $ind + $unit + 'if not _maxfix_server_ok(' + $var + ', quiet=True): raise IOError("no server")  # MAXFIX: quick server check (' + $tag + ')' + "`n"
}

function Get-Unit([string]$indent) { if ($indent.Contains("`t") -or $indent -eq '') { "`t" } else { "    " } }

$serverHelper = @'
# MAXFIX helper v2: the server can't be reached (other network, working from home...): say so, skip.
# Windows waits 20-40 s before it gives up on a missing network path, so the server's file-sharing
# port (445) is knocked first, 2 s at most in all (outside the office the name points to several
# public web addresses, each tried in turn: the knock runs in a thread and is not waited for longer).
# The answer is kept for the whole Maya session, in sys: HSTool_Run reloads this module every time,
# which would forget a module-level cache.
def _maxfix_server_ok(path=None, quiet=False):
	import sys, socket, threading
	path = path or SERVER_SOURCE_PATH
	cache = sys.__dict__.setdefault("_maxfix_hs_server", {})
	if path not in cache:
		host = path.replace("\\", "/").lstrip("/").split("/")[0]
		if host not in cache:
			answer = []
			def knock():
				try:
					socket.create_connection((host, 445), 1.5).close()
					answer.append(True)
				except Exception:
					answer.append(False)
			th = threading.Thread(target=knock)
			th.daemon = True
			th.start()
			th.join(2.0)
			cache[host] = bool(answer and answer[0])
		cache[path] = cache[host] and os.path.exists(path)
	if cache[path]:
		return True
	msg = "HardSurface Tool: can't reach the server, skipped.\n" + path
	print(msg)
	if not quiet and not cmds.about(batch=True):
		cmds.confirmDialog(icn="warning", t="HardSurface Tool", m=msg)
	return False

'@

# name, file (relative to scripts\), marker that shows it is applied, fix (text -> text)
$rules = @(
    @{ n = "paths (OneDrive)"; f = "*"; mark = 'MAXFIX: Maya''s own user folder'; fix = { param($t) Fix-Paths $t } },
    @{ n = "user name"; f = "Model_Tools\ModelTool.py"; mark = 'MAXFIX: Windows user name'; fix = { param($t)
        [regex]::Replace($t, '(?m)^(?<i>[ \t]*)current_user = os\.path\.expanduser\("~"\)\.rsplit\("/", 2\)\[-2\][ \t]*$', { param($x) $i = $x.Groups['i'].Value; "$i# MAXFIX: Windows user name (the home path splits differently on Python 3 and with OneDrive)`n${i}import getpass`n${i}current_user = getpass.getuser()" }) } },
    @{ n = "server helper"; f = "HardSurface_Tool\HardSurfaceTool.py"; mark = 'MAXFIX helper v2'; fix = { param($t)
        $helper = $serverHelper.Replace("`r`n", "`n")
        $old = [regex]::Match($t, "(?ms)^# MAXFIX: the server can't be reached.*?^\treturn False\n\n")
        if ($old.Success) { return $t.Remove($old.Index, $old.Length).Insert($old.Index, $helper) }     # v1 -> v2
        [regex]::Replace($t, '(?m)^(SERVER_DATABASE_PATH = [^\n]*\n)', { param($x) $x.Groups[1].Value + "`n" + $helper }, 'None') } },
    # (not when the open() is already inside a try:, or right after the quick check line)
    @{ n = "version check"; f = "HardSurface_Tool\HardSurfaceTool.py"; mark = 'MAXFIX: no server, update check skipped'; fix = { param($t)
        [regex]::Replace($t, '(?m)(?<!(?:try:|\(version\))[ \t]*\n)^(?<i>[ \t]*)f = open\((?<p>[^\n]*HS_TOOL_VERSION\.txt[^\n]*)\)[ \t]*\n\k<i>hs_tool_version = f\.read\(\)[ \t]*\n\k<i>f\.close\(\)[ \t]*$', { param($x)
            $i = $x.Groups['i'].Value; $u = Get-Unit $i
            "$i# MAXFIX: no server, update check skipped (the tool still opens)`n${i}hs_tool_version = TOOL_VERSION`n${i}try:`n$(Get-Ask $i $u "SERVER_SOURCE_PATH" "version")$i${u}f = open($($x.Groups['p'].Value))`n$i${u}hs_tool_version = f.read()`n$i${u}f.close()`n${i}except (IOError, OSError):`n$i${u}print(`"HardSurface Tool: can't reach the server, update check skipped.`")" }) } },
    @{ n = "setting file"; f = "HardSurface_Tool\HardSurfaceTool.py"; mark = 'MAXFIX: no server, default colors'; fix = { param($t)
        [regex]::Replace($t, '(?m)^(?<i>[ \t]*)if not os\.path\.exists\(LOCAL_SETTING_PATH\):[ \t]*\n(?<j>[ \t]+)shutil\.copy\(SERVER_SETTING_PATH, LOCAL_SETTING_PATH\)[ \t]*$', { param($x)
            $i = $x.Groups['i'].Value; $j = $x.Groups['j'].Value; $u = Get-Unit $j
            "${i}if not os.path.exists(LOCAL_SETTING_PATH):`n${j}# MAXFIX: no server, default colors`n${j}try:`n$(Get-Ask $j $u "SERVER_DATABASE_PATH" "setting")$j${u}shutil.copy(SERVER_SETTING_PATH, LOCAL_SETTING_PATH)`n${j}except (IOError, OSError):`n$j${u}default_setting = {'ui': {'frame_color': [0.7, 0.3, 0.0], 'button_color': [0.4, 0.4, 0.4], 'window_color': [0.25, 0.25, 0.25]}}`n$j${u}with open(LOCAL_SETTING_PATH, 'w') as json_file:`n$j$u${u}json.dump(default_setting, json_file)" }) } },
    # tool already edited by hand (try / except around the server files, no helper): ask the helper first
    @{ n = "quick check (version)"; f = "HardSurface_Tool\HardSurfaceTool.py"; needsHelper = $true; mark = 'MAXFIX: quick server check (version)'; fix = { param($t)
        [regex]::Replace($t, '(?m)^(?<i>[ \t]*)try:[ \t]*\n(?<j>[ \t]+)(?<open>f = open\([^\n]*HS_TOOL_VERSION\.txt)', { param($x)
            $j = $x.Groups['j'].Value
            $x.Groups['i'].Value + "try:`n" + $j + 'if not _maxfix_server_ok(SERVER_SOURCE_PATH, quiet=True): raise IOError("no server")  # MAXFIX: quick server check (version)' + "`n" + $j + $x.Groups['open'].Value }) } },
    @{ n = "quick check (setting)"; f = "HardSurface_Tool\HardSurfaceTool.py"; needsHelper = $true; mark = 'MAXFIX: quick server check (setting)'; fix = { param($t)
        [regex]::Replace($t, '(?m)^(?<i>[ \t]*)try:[ \t]*\n(?<j>[ \t]+)(?<cp>shutil\.copy\(SERVER_SETTING_PATH, LOCAL_SETTING_PATH\))[ \t]*\n(?<k>\k<i>except \(IOError, OSError\):)', { param($x)
            $j = $x.Groups['j'].Value
            $x.Groups['i'].Value + "try:`n" + $j + 'if not _maxfix_server_ok(SERVER_DATABASE_PATH, quiet=True): raise IOError("no server")  # MAXFIX: quick server check (setting)' + "`n" + $j + $x.Groups['cp'].Value + "`n" + $x.Groups['k'].Value }) } },
    @{ n = "update all Maya (folders)"; f = "HardSurface_Tool\HardSurfaceTool.py"; mark = 'MAXFIX: every Maya version folder'; fix = { param($t)
        [regex]::Replace($t, '(?m)^(?<i>[ \t]*)robocopy\(SOURCE_PATH_LIST, os\.path\.expanduser\("~"\) \+ "/maya/20\d\d/scripts"\)[ \t]*\n(?:\k<i>robocopy\(SOURCE_PATH_LIST, os\.path\.expanduser\("~"\) \+ "/maya/20\d\d/scripts"\)[ \t]*\n)*', { param($x)
            $i = $x.Groups['i'].Value; $u = Get-Unit $i
            "$i# MAXFIX: every Maya version folder there is (Documents may be on OneDrive)`n${i}maya_app_dir = cmds.internalVar(userAppDir=True)`n${i}for maya_version in sorted(v for v in os.listdir(maya_app_dir) if v.isdigit() and len(v) == 4):`n$i${u}robocopy(SOURCE_PATH_LIST, maya_app_dir + maya_version + `"/scripts`")`n" }) } }
)
# buttons that need the server: a guard line at the start of the function
foreach ($g in @(@("update_tool_for_this_maya", ""), @("update_tool_for_all_maya", ""), @("open_hs_tool_document", "SERVER_DATABASE_PATH"), @("change_user_command_file", "SERVER_DATABASE_PATH"))) {
    $name = $g[0]; $arg = $g[1]
    $rules += @{ n = "guard $name"; f = "HardSurface_Tool\HardSurfaceTool.py"; needsHelper = $true; mark = "MAXFIX guard $name"; fix = [scriptblock]::Create(@"
param(`$t)
[regex]::Replace(`$t, '(?m)^(def $name\([^)]*\):[ \t]*\n)(?<i>[ \t]+)', { param(`$x) `$x.Groups[1].Value + `$x.Groups['i'].Value + 'if not _maxfix_server_ok($arg): return  # MAXFIX guard $name' + "``n" + `$x.Groups['i'].Value })
"@) }
}
$rules += @{ n = "guard library"; f = "Model_Tools\ModelTool.py"; mark = 'MAXFIX guard library'; fix = { param($t)
    [regex]::Replace($t, '(?m)^(def open_library_tool\([^)]*\):[ \t]*\n)(?<i>[ \t]+)', { param($x)
        $i = $x.Groups['i'].Value; $u = Get-Unit $i
        $x.Groups[1].Value + "${i}if not os.path.exists(SERVER_DATABASE_PATH):  # MAXFIX guard library: no server`n$i${u}cmds.warning(`"HardSurface Tool: can't reach the server, Library skipped. `" + SERVER_DATABASE_PATH)`n$i${u}return`n$i" }) } }
$rules += @{ n = "guard Image Camera help"; f = "Model_Tools\Scripts\Python\image_camera.py"; mark = 'MAXFIX guard help'; fix = { param($t)
    [regex]::Replace($t, '(?m)^(?<i>[ \t]*)os\.startfile\((?<p>r''\\\\virtuosgames[^)]*)\)[ \t]*$', { param($x)
        $i = $x.Groups['i'].Value; $u = Get-Unit $i; $p = $x.Groups['p'].Value
        "${i}if not os.path.exists($p):  # MAXFIX guard help: no server`n$i${u}cmds.warning(`"Image Camera: can't reach the server, help skipped.`")`n$i${u}return`n${i}os.startfile($p)" }) } }

$pathFiles = @("HardSurface_Tool\HardSurfaceTool.py", "BakeSet_Tools\BakeSetTool.py", "Check_Tools\CheckTool.py", "Model_Tools\ModelTool.py",
    "Model_Tools\Scripts\Python\RSTools\Shader_Kit.py", "Normal_Tools\NormalTools_Main.py", "UV_Tools\UVToolsMain.py", "UV_Tools\Scripts\Python\UVChecker.py")

# ---------------------------------------------------------------------------------------------- run
function Repair-Scripts([string]$scripts) {
    Write-Host ""
    Write-Host "== $scripts"
    $files = @{}
    foreach ($r in $rules) { foreach ($f in $(if ($r.f -eq "*") { $pathFiles } else { @($r.f) })) { $files[$f] = $true } }
    $changed = 0
    foreach ($rel in ($files.Keys | Sort-Object)) {
        $path = Join-Path $scripts $rel
        if (-not (Test-Path -LiteralPath $path)) { Write-Host ("   {0,-46} not there, skipped" -f $rel); continue }
        $raw = $latin.GetString([IO.File]::ReadAllBytes($path))
        $nl = $(if ($raw.Contains("`r`n")) { "`r`n" } else { "`n" })
        $text = $raw.Replace("`r`n", "`n")
        $notes = @()
        foreach ($r in $rules) {
            if ($r.f -ne "*" -and $r.f -ne $rel) { continue }
            if ($r.f -eq "*" -and $pathFiles -notcontains $rel) { continue }
            if ($text.Contains($r.mark)) { $notes += "$($r.n): already"; continue }
            $script:hasHelper = $text.Contains('def _maxfix_server_ok')
            if ($r.needsHelper -and -not $script:hasHelper) { $notes += "$($r.n): needs the server helper, skipped"; continue }
            $new = & $r.fix $text
            if ($new -ne $text) { $text = $new; $notes += "$($r.n): FIXED" } else { $notes += "$($r.n): code not found, skipped" }
        }
        $out = $text.Replace("`n", $nl)
        if ($out -ne $raw) {
            $bak = Join-Path (Split-Path $scripts -Parent) "_install_backup\$stamp\scripts\$rel"
            New-Item -ItemType Directory -Force (Split-Path $bak -Parent) | Out-Null
            Copy-Item -LiteralPath $path $bak
            [IO.File]::WriteAllBytes($path, $latin.GetBytes($out))
            $pyc = [IO.Path]::ChangeExtension($path, ".pyc")
            if (Test-Path -LiteralPath $pyc) { Remove-Item -LiteralPath $pyc -Force }
            $changed++
        }
        Write-Host ("   {0,-46} {1}" -f $rel, ($notes -join "; "))
    }
    Write-Host "   $changed file(s) changed$(if ($changed) { ", old ones in _install_backup\$stamp\scripts" })"
}

try {
    $targets = @()
    if ($Target -ne "") {
        $t = $Target.TrimEnd('\', '"')
        if (Test-Path -LiteralPath (Join-Path $t "scripts\HardSurface_Tool")) { $t = Join-Path $t "scripts" }
        if (-not (Test-Path -LiteralPath (Join-Path $t "HardSurface_Tool"))) { throw "No HardSurface_Tool in `"$t`" (give the scripts folder that holds it)." }
        $targets += $t
    } else {
        $maya = $(if ($env:MAYA_APP_DIR) { $env:MAYA_APP_DIR } else { Join-Path ([Environment]::GetFolderPath("MyDocuments")) "maya" })
        Write-Host "Maya folder: $maya"
        foreach ($d in (Get-ChildItem -LiteralPath $maya -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '^20\d\d$' })) {
            $s = Join-Path $d.FullName "scripts"
            if (Test-Path -LiteralPath (Join-Path $s "HardSurface_Tool")) { $targets += $s } else { Write-Host "   $($d.Name): no HardSurface Tool, skipped" }
        }
        if (-not $targets) { Write-Host "No Maya version with HardSurface Tool found." }
    }
    foreach ($s in $targets) { Repair-Scripts $s }
    Write-Host ""
    Write-Host "Done. Open HardSurface Tool again (Maya may stay open)."
    $code = 0
} catch {
    Write-Host ""
    Write-Host "[ERROR] $($_.Exception.Message)"
    $code = 1
}
if (-not $NoPause) { Read-Host "Press Enter to close" | Out-Null }
exit $code
