# MapPoint 2.5.7

Trace map regions, edit outline vertices and export coordinates for your own maps. MapPoint runs locally on your computer. The desktop editor includes the MapPointCore Python library.

[English guide](MapPointDocs/guide.en.md) · [Руководство на русском](MapPointDocs/guide.ru.md) · [Deutsches Handbuch](MapPointDocs/guide.de.md) · [PDF](MapPointDocs/MapPoint_2_5_Guide.pdf)

![MapPoint desktop with one fictional region selected and its coordinates visible](MapPointDocs/desktop.png)

## Start on Windows

- **Portable build** — if you have the Windows x64 package, extract the entire folder and open `MapPoint.exe`. Keep the `_internal` folder next to it.
- **Source code** — install 64-bit Python 3.12 or 3.13, extract the project and double-click `Start MapPoint.cmd`. On first use it downloads dependencies into a local `.venv` folder. This requires internet access.

The language menu lists **English**, **RU**, then **Deutsch**. The first launch of 2.5.7 starts in English even after upgrading. The editor remembers your next choice.

On smaller screens, use **Settings** to show advanced tools and **Coordinates** to toggle the side panel. Press **F11** for full screen and **Esc** to exit.

## Trace a region

1. Open the [fictional sample map](MapPointDocs/sample.png) with **Open image**.
2. Select **All regions · map** and click **Prepare regions**. Click the fill inside Merevale. For a single selection without preprocessing, use **Color · click**.
3. Shift-click to combine regions. Ctrl-drag a vertex to edit the outline. Scroll to zoom and right-drag to pan.
4. Save the coordinates or export SVG, JSON, JavaScript or interactive HTML. Results use the original image size. Save before closing the session.

**Black borders** protects boundary lines during analysis. **Exclude black** keeps those lines out of the region list and exports. To select a black fill, clear **Exclude black** and repeat the analysis. Press F1 for the [quick reference](MapPointDocs/quick.en.md).

## Русский

Распакуйте архив полностью. В готовой сборке для Windows откройте `MapPoint.exe`. Для запуска из исходников установите 64-разрядный Python 3.12 или 3.13 и дважды нажмите `Start MapPoint.cmd`. При первом запуске для установки зависимостей нужен интернет. На верхней панели выберите **RU**. [Памятка](MapPointDocs/quick.ru.md)

## Deutsch

Entpacken Sie das gesamte Archiv. Öffnen Sie in der Windows-Version `MapPoint.exe`. Für den Quellcode installieren Sie Python 3.12 oder 3.13 (64 Bit) und starten Sie `Start MapPoint.cmd`. Beim ersten Start ist eine Internetverbindung erforderlich. Wählen Sie oben **Deutsch**. [Kurzanleitung](MapPointDocs/quick.de.md)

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
