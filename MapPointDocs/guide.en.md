# English · MapPoint 2.5.7 user guide

MapPoint traces colored areas and exports their coordinates. Processing runs locally. After installation, you can work offline.

## 1. Install on Windows

**Portable ZIP** — extract the whole folder and open **MapPoint.exe**. Keep the _internal folder beside the launcher. Python is included. The following instructions cover the source edition.

Install 64-bit Python 3.12 or 3.13. Extract the entire ZIP into a new folder. Double-click **Start MapPoint.cmd**. The first start downloads dependencies. For manual setup, open PowerShell in the folder containing main.py and run the following commands.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

On subsequent runs use the same launcher. If py is unavailable, replace py -3 with python. No PowerShell activation is required. If environment creation fails, fix that error before continuing.

## 2. Trace your first region

The first launch after updating opens in English. Choose English, RU or Deutsch at the top. Your choice is saved. Press F1 for the quick reference. Select Open image. Start with a clear PNG map. JPG, WebP, BMP, TIFF and SVG are also supported. SVG import uses CairoSVG and the native Cairo library. If SVG import fails, try a PNG copy. SVG export works without Cairo.

- **All regions · map**. Click Prepare regions, wait for processing and click inside a region. Colors sets the palette size. Increase it if similar fills merge. Size (px) limits the longer side of the working copy. For thin borders, try increasing it from 1600 to 2400.
- **Color · click**. Click a fill directly. MapPoint selects a connected region around that point. Start with RGB distance 36. Lower it if adjacent colors leak in or raise it if the fill breaks into patches.
- **Hatching**. Click a set of repeated strokes. Gaps controls how nearby fragments are joined.

## 3. Handle labels and borders

Keep Ignore text and Black borders enabled. Turn on Text mask to inspect the pink areas. Increase Letter area for large labels. Disable Single letters if short lines disappear. For grainy JPEGs, try Photo / noisy scan. Smoothing may remove fine detail.

**Exclude black** keeps borders between regions without exporting the ink as a region. Clear it to select black fills. Run Prepare regions again after changes. Try Repair 1 or 2 to close short gaps. Restore 0 if necessary openings disappear. Repeat the analysis or click again after changing settings. Inspect complex labels and small enclaves manually.

## 4. Edit points and coordinates

Left-click selects a region. Shift + click adds a region. Merge before moving vertices. Enable Points and SVG overlay. Hold Ctrl and drag a vertex with the left button. Ctrl + Z undoes an edit. Scroll to zoom, right-drag to pan and double right-click to reset the view.

Lower Tolerance to retain more vertices. In click modes, increase Vertices only from zero to reveal Max. spacing. For example, 20 splits straight edges into segments of up to 20 original pixels. Repeat the selection.

The origin is the upper left. X increases to the right and Y downwards. Offsets and scale change exported coordinates using x′ = x × scale + X and the same rule for Y. Enter −100 in X to subtract 100 horizontally. The underlying map stays in place.

## 5. Save your work

On the right, choose Outline (vertices) or Pixels (entire region), then a format. Moving vertices changes the outline. The pixel mask stays as detected. Copy coordinates includes all points even when the preview is truncated. Add to list collects multiple sets. Copy the list before closing the window.

The top SVG, JSON and HTML buttons export computed outlines. In All regions · map this includes all prepared regions. JS exports just the selected region when one is active. For islands and holes, prefer JSON to keep rings separate. HTML opens offline as a viewer. It cannot restore an editing session. Save before rerunning analysis, opening another image or quitting.
