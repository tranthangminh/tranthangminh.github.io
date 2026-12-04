@echo off
setlocal EnableExtensions
rem ============================================================================================
rem  Maya Tools installer. Double-click: a menu. Or with an option:
rem    Install.bat /tools     MayaTools\          -> <maya>\scripts\MayaTools  (mirrored: old files
rem                                                   of the tool are removed; kept:
rem                                                   MAX_Collections\ShortcutMaster\Data)
rem    Install.bat /scripts   maya_YEAR\scripts\  -> <maya>\<year>\scripts     (HS Tool, Check, ...)
rem    Install.bat /prefs     maya_YEAR\prefs\    -> <maya>\<year>\prefs       (shelf, hotkeys, ...)
rem    Install.bat /allscripts  MayaTools + scripts + prefs\shelves only (no other prefs, Maya may stay
rem                           open; a loaded shelf is saved again by Maya when it quits, see the note)
rem    Install.bat /all       all three
rem  <year> = every Maya version: the year folders already in <maya> and the Maya versions
rem  installed in Program Files. scripts / prefs are merged (same name replaced, others stay);
rem  the part that gets replaced is first copied to <maya>\<year>\_install_backup\<date_time>\.
rem  <maya> = MAYA_APP_DIR when set, else <Documents>\maya (OneDrive Documents too).
rem  prefs / shelves: Maya saves full paths (shelf icons: C:/Users/Max/OneDrive/Documents/maya/...);
rem  after copying, _install_paths.ps1 sets them to this PC's maya folder and Maya version.
rem  Only prefs needs Maya closed (Maya writes its prefs again when it quits): MayaTools and scripts
rem  install while Maya runs (/all then installs them and skips prefs, with a note).
rem  "Install maya tools by max.bat" runs Install.bat /tools, "Install all scripts.bat" /allscripts.
rem  Tests: a second argument = another maya folder (no pause; Maya counts as running only when
rem  MAXINSTALL_TEST_RUNNING=1), e.g.   Install.bat /all "D:\temp\maya"
rem ============================================================================================

set "SRC=%~dp0"
set "TEST=%~2"
set "DO_TOOLS=" & set "DO_SCRIPTS=" & set "DO_PREFS=" & set "DO_SHELVES="
set "MODE=%~1"
if "%MODE%"=="" goto :menu
goto :mode

:menu
echo.
echo  Maya Tools by Max - install
echo  ---------------------------------------------------------------
echo   1. MayaTools                -^> maya\scripts\MayaTools
echo   2. Scripts in maya_YEAR     -^> maya\^<year^>\scripts  (HS Tool, Check, Model, Normal, UV, BakeSet...)
echo   3. Prefs in maya_YEAR       -^> maya\^<year^>\prefs    (shelf, hotkeys, marking menu, userPrefs...) - close Maya first
echo   4. All (1 + 2 + 3)       - with Maya open, prefs are skipped
echo   Q. Quit
echo.
choice /C 1234Q /N /M " Choose 1, 2, 3, 4 or Q: "
if errorlevel 5 exit /b 0
if errorlevel 4 (set "MODE=/all" & goto :mode)
if errorlevel 3 (set "MODE=/prefs" & goto :mode)
if errorlevel 2 (set "MODE=/scripts" & goto :mode)
set "MODE=/tools"

:mode
if /I "%MODE%"=="/tools"   set "DO_TOOLS=1"
if /I "%MODE%"=="/scripts" set "DO_SCRIPTS=1"
if /I "%MODE%"=="/prefs"   set "DO_PREFS=1"
if /I "%MODE%"=="/allscripts" set "DO_TOOLS=1" & set "DO_SCRIPTS=1" & set "DO_SHELVES=1"
if /I "%MODE%"=="/all"     set "DO_TOOLS=1" & set "DO_SCRIPTS=1" & set "DO_PREFS=1"
if not defined DO_TOOLS if not defined DO_SCRIPTS if not defined DO_PREFS (
    echo [ERROR] Unknown option "%MODE%". Use /tools, /scripts, /prefs, /allscripts or /all.
    goto :fail
)

if defined DO_TOOLS if not exist "%SRC%MayaTools\" (
    echo [ERROR] MayaTools folder not found next to Install.bat.
    goto :fail
)
if defined DO_SCRIPTS if not exist "%SRC%maya_YEAR\scripts\" (
    echo [ERROR] maya_YEAR\scripts folder not found next to Install.bat.
    goto :fail
)
if defined DO_SHELVES if not exist "%SRC%maya_YEAR\prefs\shelves\" (
    echo [ERROR] maya_YEAR\prefs\shelves folder not found next to Install.bat.
    goto :fail
)
if defined DO_PREFS if not exist "%SRC%maya_YEAR\prefs\" (
    echo [ERROR] maya_YEAR\prefs folder not found next to Install.bat.
    goto :fail
)

set "MAYA="
if defined TEST set "MAYA=%TEST%"
if not defined MAYA if defined MAYA_APP_DIR set "MAYA=%MAYA_APP_DIR%"
if not defined MAYA (
    for /f "usebackq delims=" %%D in (`powershell -NoProfile -Command "[Environment]::GetFolderPath('MyDocuments')"`) do set "MAYA=%%D\maya"
)
if not defined MAYA (
    echo [ERROR] Documents folder not found.
    goto :fail
)

rem only prefs needs Maya closed: with Maya running, prefs alone stops, /all skips prefs
set "RUNNING="
set "PREFS_SKIPPED="
set "CHECK="
if defined DO_PREFS set "CHECK=1"
if defined DO_SHELVES set "CHECK=1"
if defined CHECK (
    if defined TEST (
        if "%MAXINSTALL_TEST_RUNNING%"=="1" set "RUNNING=1"
    ) else (
        tasklist /FI "IMAGENAME eq maya.exe" 2>nul | find /I "maya.exe" >nul && set "RUNNING=1"
    )
)
if defined RUNNING if defined DO_PREFS (
    if not defined DO_TOOLS if not defined DO_SCRIPTS (
        echo [ERROR] Maya is running. Prefs need Maya closed: close every Maya window, then install prefs again.
        goto :fail
    )
    set "DO_PREFS="
    set "PREFS_SKIPPED=1"
)

for /f "usebackq delims=" %%T in (`powershell -NoProfile -Command "Get-Date -Format yyyyMMdd_HHmmss"`) do set "STAMP=%%T"
echo.
echo Installing into "%MAYA%"

rem ---- MayaTools -> <maya>\scripts\MayaTools
if defined DO_TOOLS (
    rem The Data folder of Shortcut Master holds the user's shortcuts, made in Maya, not in the repo:
    rem excluded by its full destination path, so the mirror neither deletes nor touches it.
    robocopy "%SRC%MayaTools" "%MAYA%\scripts\MayaTools" /MIR /XD __pycache__ "%MAYA%\scripts\MayaTools\MAX_Collections\ShortcutMaster\Data" /R:1 /W:1 /NFL /NDL /NJH /NJS /NP >nul
    if errorlevel 8 (
        echo [ERROR] Copying MayaTools failed.
        goto :fail
    )
    echo   MayaTools                 done
)

rem ---- maya_YEAR\scripts / prefs -> <maya>\<year>\scripts / prefs, every version
if not defined DO_SCRIPTS if not defined DO_PREFS if not defined DO_SHELVES goto :done
set "VERS= "
for /d %%V in ("%MAYA%\20??") do call :addver "%%~nxV"
for /d %%V in ("%ProgramFiles%\Autodesk\Maya20??") do call :addinstalled "%%~nxV"
if "%VERS%"==" " (
    echo   No Maya version found: maya_YEAR not copied.
    goto :done
)
echo   Maya versions:%VERS%
set "FAILED="
for %%Y in (%VERS%) do (
    if defined DO_SCRIPTS call :part %%Y scripts
    if defined DO_PREFS call :part %%Y prefs
    if defined DO_SHELVES call :part %%Y prefs\shelves
)
if defined FAILED goto :fail

:done
echo.
if defined PREFS_SKIPPED echo [NOTE] Maya is running: prefs were NOT installed. Close Maya, then run Install.bat and choose 3.
if defined RUNNING if defined DO_SHELVES echo [NOTE] Maya is running: Maya saves its loaded shelves again when it quits, over the new ones. Close Maya without saving shelves, or run this again after closing Maya.
echo Done.
if not defined TEST pause
exit /b 0

:fail
echo.
echo Install stopped.
if not defined TEST pause
exit /b 1

rem ---- helpers --------------------------------------------------------------------------------
:addinstalled
set "N=%~1"
call :addver "%N:Maya=%"
exit /b 0

:addver
set "Y=%~1"
rem only 4-digit years (2018, 2027...)
echo %Y%| findstr /R "^20[0-9][0-9]$" >nul || exit /b 0
echo %VERS% | find " %Y% " >nul && exit /b 0
set "VERS=%VERS%%Y% "
exit /b 0

rem :part <year> <scripts|prefs|prefs\shelves>: back up <maya>\<year>\<part>, then merge maya_YEAR\<part> into it
:part
set "DST=%MAYA%\%~1\%~2"
set "BAK=%MAYA%\%~1\_install_backup\%STAMP%\%~2"
set "NOTE="
if exist "%DST%\" (
    robocopy "%DST%" "%BAK%" /E /R:1 /W:1 /NFL /NDL /NJH /NJS /NP >nul
    set "NOTE=  (old one in _install_backup\%STAMP%)"
)
robocopy "%SRC%maya_YEAR\%~2" "%DST%" /E /XD __pycache__ /R:1 /W:1 /NFL /NDL /NJH /NJS /NP >nul
if errorlevel 8 (
    echo   %~1 %~2  [ERROR] copy failed
    set "FAILED=1"
    exit /b 0
)
rem prefs saved by Maya hold full paths of the PC that saved them (shelf icons...): set them to this PC
set "PATHNOTE="
if /I not "%~2"=="scripts" (
    for /f "usebackq delims=" %%N in (`powershell -NoProfile -ExecutionPolicy Bypass -File "%SRC%_install_paths.ps1" -Src "%SRC%maya_YEAR\%~2" -Dst "%DST%" -Maya "%MAYA%" -Year "%~1"`) do set "PATHNOTE=%%N"
)
echo   %~1 %~2  done%NOTE%%PATHNOTE%
exit /b 0