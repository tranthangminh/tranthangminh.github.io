# Changelog

## Unreleased

### Added
- `_Pack plugin zip.bat` packs Install.bat, README.md, the .ccx, the shortcut and the "Layer Export, Rename & Sort by Max" plugin folder into the zip the website serves.
- `Photoshop plugin folder.lnk` opens the folder Photoshop loads the plugin from, for installing by hand on computers that block .bat files.

### Changed
- The plugin files live in the "Layer Export, Rename & Sort by Max" folder; Install.bat sits next to it and copies that whole folder.
- The website download buttons serve the zip instead of the .ccx, and the install guide covers Install.bat, the shortcut and the .ccx.
- Export restores every selected layer's original visibility instead of showing only the top one, and the whole export is one history step.
- The export location is remembered between sessions.
- Rename previews list the same layers the rename buttons change, including with "Rename all layers in the document".
- Transform Layer Size labels now say "Stretch" and "Center to Canvas", which is what they do.
- README describes the current tabs and the three ways to install.

### Fixed
- Reset an Image & Mask Subject no longer crops and saves the main document when Part 4 runs without Part 1.
- The saved default for Rename Digits matches the panel's default (2).
- TIFF export uses the same save stage as WebP export.

### Removed
- The duplicate `permissions` block in `manifest.json`.
- Unused code: the HTML fragment loader, the standalone Mine tab bootstrap, the unused `layer.svg` icon and duplicated Mine helpers.
