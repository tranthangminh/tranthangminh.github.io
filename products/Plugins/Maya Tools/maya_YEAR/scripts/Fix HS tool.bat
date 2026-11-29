@echo off
rem Fix HS tool: patches the HardSurface Tool set from the server so it runs without the server
rem (and with Documents on OneDrive). Double-click: every <Documents>\maya\<year>\scripts that has it.
rem Drag a scripts folder onto this file to patch that folder instead. Maya may stay open.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Fix HS tool.ps1" %*
