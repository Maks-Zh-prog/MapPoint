# MapPoint

## 2.5.8

- Show All regions, By color and Hatching side by side when the editor opens.
- Show a color sample and click instructions for direct selections. Show palette size only for full-map processing.
- Clarify in all three guides that an explicit language choice persists across updates.

## 2.5.7

- Add an application icon, recorded selection walkthrough and sample coordinate exports.
- Bundle library notices and prepare matching source archives with SHA-256 checks.
- Verify the portable launcher and desktop build on Windows without publishing releases.

- Size the initial desktop window to the available work area. Compact toolbars on small displays.
- Toggle advanced settings and coordinates independently. F11 toggles full screen, Esc exits it.
- Allow scrolling when large fonts exceed the available panel space.

## 2.5.6

- Shift-click joins across narrow shared ink borders in map and color modes. The source image stays unchanged.
- Added a persistent shortcut strip in English, Russian and German.

## 2.5.5

- The language menu and command-line options list English, RU and Deutsch in that order.
- Use English on first launch after upgrading. Save an explicit language choice separately from earlier automatic defaults.
- The Windows source launcher accepts Python 3.12 or 3.13 and can use either py or python. It checks the existing environment before starting.
- Use PySide6 Essentials to reduce the size of the first download. Updated all three guides.

## 2.5.4

- Exclude black ink by default. Protected boundaries separate regions without becoming selectable shapes or consuming palette slots.
- Added Exclude black, the `exclude_black` Python option and the `--include-black` command line switch.
- Prevent text cleanup from copying a neighbouring fill across a protected boundary.
- Start in English on a fresh install and preserve existing language preferences.
- Added a Windows source launcher, a sample map, package smoke tests and GitHub Actions for testing and building.

## 2.5.3

- All regions now detects fine ink by comparing both sides at original resolution and repairs short breaks on diagonal borders.
- Reading aligned glyphs before reduction and checking enclosed strokes in context prevents false holes from map labels.
- Suppress local JPEG colour noise near labels and boundaries while keeping transparent water and protected enclaves.
- The direct color picker and the public API are unchanged.

## 2.5.2

- Extracted the standalone MapPointCore library. Both desktop and headless workflows use the same processing, picking and export functions.
- Added a Python API, command line, sample and installable wheel configuration. The separate library archive includes the built wheel.
- Retained desktop imports from 2.5.1 as compatibility aliases. Old files, coordinates and the 2.5 license remain valid.

## 2.5.1

- Updated internal imports and local links after renaming all six subdirectories.
- For scripts using internal modules, replace `MapPoint.core` with `MapPoint.MapPointCore`, `MapPoint.gui` with `MapPoint.MapPointUI` and `MapPoint.exporters` with `MapPoint.MapPointExport`. Public entry points in `MapPoint.pipeline` and `MapPoint.atlas` are unchanged.
- Translation files now live in `MapPoint/MapPointLocales`. Help and license files live in `MapPointDocs`. Tests live in `MapPointTests`.
- Both `python main.py` and `python -m MapPoint` use the same launcher. The 2.5 license, guides and data formats are unchanged.

## 2.5

- Renamed the distribution folder, Python package, window, help and HTML export to MapPoint.
- The default JavaScript variable is now `mapPoint`. Existing exported files remain unchanged.
- The language preference is copied from the previous desktop version on first launch.
- Added an offline license viewer with the original third-party notices.

## 2.4

- Switch between Russian, English and German without losing the open image, selected outline, coordinate edits or session list. The local preference persists between launches.
- Open the quick reference with F1 or read the full guide from the toolbar. All three languages are available offline.
- Export interactive HTML in the current language. Coordinate formats and JSON keys stay language independent.
- Skip bounding-box calculations for large regions excluded by the small text fragment filter.

## 2.3

- Improved black-border preservation and text detection on maps. Added controls for gap repair and black borders.
- The desktop interface offers map regions, click-based color selection and hatching.

## 2.2

- Added point markers, vertex dragging, maximum spacing and click-based selection.
