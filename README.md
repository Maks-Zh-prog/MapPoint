![MapPoint — trace map regions and export coordinates](MapPointDocs/banner.svg)

[![Tests and Windows builds](https://github.com/Maks-Zh-prog/MapPoint/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/Maks-Zh-prog/MapPoint/actions/workflows/checks.yml)
[![Windows x64 releases](https://img.shields.io/badge/Windows_x64-Releases-14655c)](https://github.com/Maks-Zh-prog/MapPoint/releases)
[![License](https://img.shields.io/badge/License-personal_%26_educational_use-983e16)](LICENSE)

# MapPoint 2.5.7

Turn colored regions on a scanned or digital map into editable outlines. Click a province, Shift-click its neighbor, then copy the vertices for JavaScript or export an interactive HTML map. MapPoint processes the image locally. The desktop editor includes the MapPointCore Python library.

[English guide](MapPointDocs/guide.en.md) · [Руководство на русском](MapPointDocs/guide.ru.md) · [Deutsches Handbuch](MapPointDocs/guide.de.md) · [PDF](MapPointDocs/MapPoint_2_5_Guide.pdf)

![Selection of Merevale, Shift-click on Redcliff and undo in the desktop app](MapPointDocs/selection.gif)

[Full-size screenshot](MapPointDocs/desktop.png) · [Sample map](MapPointDocs/sample.png) · [Report a bug](https://github.com/Maks-Zh-prog/MapPoint/issues/new?template=bug_report.yml)

## Start on Windows

- **Portable build** — choose `MapPoint-2.5.7-Windows-x64.zip` under [Releases](https://github.com/Maks-Zh-prog/MapPoint/releases) when available. Extract the entire folder and open `MapPoint.exe`. Keep `_internal` beside it. Python is included. This build is unsigned.
- **Before the first release** — use the source instructions below. Repository members can also download the **MapPoint-portable** artifact from a successful [build](https://github.com/Maks-Zh-prog/MapPoint/actions/workflows/checks.yml). Extract both ZIPs.
- **Source code** — install 64-bit Python 3.12 or 3.13, extract the project and double-click `Start MapPoint.cmd`. On first use it downloads dependencies into a local `.venv` folder. This requires internet access.

The sample PNG works offline. SVG import requires native Cairo. SVG export works without it.

The language menu lists **English**, **RU**, then **Deutsch**. The first launch of 2.5.7 starts in English even after upgrading. The editor remembers your next choice.

On smaller screens, use **Settings** to show advanced tools and **Coordinates** to toggle the side panel. Press **F11** for full screen and **Esc** to exit.

## Trace a region

1. Open the [fictional sample map](MapPointDocs/sample.png) with **Open image**.
2. Select **All regions · map** and click **Prepare regions**. Click the fill inside Merevale. For a single selection without preprocessing, use **Color · click**.
3. Shift-click to combine regions. Ctrl-drag a vertex to edit the outline. Scroll to zoom and right-drag to pan.
4. Save the coordinates or export SVG, JSON, JavaScript or interactive HTML. Results use the original image size. Save before closing the session.

**Black borders** protects boundary lines during analysis. **Exclude black** keeps those lines out of the region list and exports. To select a black fill, clear **Exclude black** and repeat the analysis. Press F1 for the [quick reference](MapPointDocs/quick.en.md).

## Example outputs

The sample uses fictional place names. Coordinates start at the upper-left corner and increase to the right and down. With a tolerance of 3 pixels, [Merevale](MapPointDocs/examples/merevale.js) and [Redcliff](MapPointDocs/examples/redcliff.js) produce separate JavaScript arrays. The [JSON export after merging](MapPointDocs/examples/combined.json) includes the rest of the map and preserves contour rings.

To request permission for other uses, [open a permission request](https://github.com/Maks-Zh-prog/MapPoint/issues/new?template=permission.yml). Include only information you can share publicly. A request does not grant permission.

## Русский

Готовые сборки появятся в [Releases](https://github.com/Maks-Zh-prog/MapPoint/releases). Распакуйте архив полностью. В готовой сборке для Windows откройте `MapPoint.exe`. Для запуска из исходников установите 64-разрядный Python 3.12 или 3.13 и дважды нажмите `Start MapPoint.cmd`. При первом запуске для установки зависимостей нужен интернет. На верхней панели выберите **RU**. [Памятка](MapPointDocs/quick.ru.md)

## Deutsch

Die Windows-Pakete finden Sie nach der Veröffentlichung unter [Releases](https://github.com/Maks-Zh-prog/MapPoint/releases). Entpacken Sie das gesamte Archiv. Öffnen Sie in der Windows-Version `MapPoint.exe`. Für den Quellcode installieren Sie Python 3.12 oder 3.13 (64 Bit) und starten Sie `Start MapPoint.cmd`. Beim ersten Start ist eine Internetverbindung erforderlich. Wählen Sie oben **Deutsch**. [Kurzanleitung](MapPointDocs/quick.de.md)

## Development

For manual setup on Windows, run these commands from the folder containing `main.py`.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

On Linux, use `python3 -m venv .venv` and replace the interpreter path with `.venv/bin/python`. SVG input requires CairoSVG and the native Cairo library. PNG, JPEG and SVG output work without Cairo. Use trusted local files. Review outlines before using them in a publication.

- [Python API and command line](MapPointCore.md) · [Example](example_core.py)
- [Builds, tests and release checklist](RELEASING.md)
- [Changes](CHANGELOG.md) · [Localization](MapPointDocs/localization.md)

## License · Лицензия · Lizenz

[English](MapPointDocs/license.en.md) · [RU](MapPointDocs/license.ru.md) · [Deutsch](MapPointDocs/license.de.md) · [PDF](MapPointDocs/MapPoint_2_5_License.pdf)

**English** · Free for personal non-commercial and educational use. Other uses require prior written permission, subject to section 5. Read the [terms](MapPointDocs/license.en.md) before use. Open License in the toolbar at any time.

**RU** · Бесплатно для личных некоммерческих и учебных целей. Для остальных целей требуется предварительное письменное разрешение автора с учётом исключений в разделе 5. До начала работы прочитайте [соглашение](LICENSE). В программе оно доступно по кнопке «Лицензия».

**Deutsch** · Kostenlos für private, nicht kommerzielle Zwecke und Bildungszwecke. Sonstige Nutzungen erfordern vorbehaltlich Abschnitt 5 eine vorherige schriftliche Erlaubnis. Lesen Sie die [Bedingungen](MapPointDocs/license.de.md) vor der Nutzung. Die Schaltfläche „Lizenz“ öffnet den Vertrag.

[Third-party notices](THIRD_PARTY_NOTICES.md) apply separately. This independent project is not affiliated with Microsoft.
