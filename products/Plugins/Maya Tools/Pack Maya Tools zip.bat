@echo off
rem Pack Maya Tools zip: maya_YEAR + MayaTools + "Drag this into Maya to Install.mel" + "Install all scripts.bat" (with Install.bat and
rem _install_paths.ps1 it needs) -> ..\Maya Tools.zip, replacing the old one (kept in %TEMP%\MayaToolsZip_backup).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Pack Maya Tools zip.ps1"
pause
