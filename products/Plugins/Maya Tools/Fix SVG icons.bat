@echo off
rem Fix SVG icons: makes SVG icons drawn in Illustrator show in Maya 2018/2019 too (Qt 5.6 ignores
rem their <style> block). Double-click: every .svg under MayaTools. Or drag .svg files / folders here.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0Fix SVG icons.ps1" %*
