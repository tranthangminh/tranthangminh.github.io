@echo off
rem Installs MayaTools into <Documents>\maya\scripts\MayaTools and maya_YEAR\scripts into every
rem <Documents>\maya\<year>\scripts, plus prefs\shelves only (no other prefs; Maya may stay open). See Install.bat /allscripts.
call "%~dp0Install.bat" /allscripts %*
