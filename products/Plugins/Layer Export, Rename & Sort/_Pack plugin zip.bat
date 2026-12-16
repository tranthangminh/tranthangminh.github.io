@echo off
rem Pack plugin zip: Install.bat, README.md, the .ccx, the plugin folder shortcut and the "Layer Export, Rename & Sort by Max"
rem folder -> "Layer Export, Rename & Sort by Max.zip" here, replacing the old one (kept in %TEMP%\LayerXRSZip_backup).
rem This zip is the file the website download buttons serve.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0_Pack plugin zip.ps1"
pause
