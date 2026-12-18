# MapPoint 2.5.8 for Windows x64

Trace map regions from an image, adjust the vertices and export SVG, JSON, JavaScript or an interactive HTML map. English, Russian and German are included. Processing runs locally.

## Choose a download

- **MapPoint-2.5.8-Windows-x64.zip** contains the desktop application and Python. Extract the entire ZIP into a new folder. Open **MapPoint.exe** and leave **_internal** beside it.
- **mappointcore-2.5.8-py3-none-any.whl** is the standalone Python library for developers. The desktop app already includes it.
- **MapPoint-2.5.8-library-sources.zip** contains the upstream Qt, PySide, Shiboken and CairoSVG source archives. These are optional for running the editor.

## First map

Choose **By color** beside **Open image** to trace a single fill with a click. For a full map, use **All regions**. The **Hatching** tab selects groups of strokes.

Open `_internal/MapPointDocs/sample.png`, click **Prepare regions** and choose Merevale. Shift-click Redcliff to merge them. Press Ctrl+Z to undo, F11 for full screen or F1 for help. Save before closing the session.

## Limitations

This build is unsigned. Importing SVG requires native Cairo. PNG and JPEG input and SVG export work without it. Check outlines on noisy scans and around thin borders before publishing a map. The exported HTML file is a viewer.

## Русский

Распакуйте Windows-архив целиком и запустите **MapPoint.exe**. Python уже включён. Вверху выберите **RU**. Нажмите F1 для подсказок. Для объединения областей удерживайте Shift при выборе второй области.

## Deutsch

Entpacken Sie das gesamte Windows-Archiv und öffnen Sie **MapPoint.exe**. Python ist enthalten. Wählen Sie oben **Deutsch**. F1 öffnet die Hilfe. Halten Sie beim Anklicken der zweiten Region die Umschalttaste gedrückt.

## License

Free for personal non-commercial and educational use. Additional uses require written permission as described in LICENSE. The package includes separate notices for third-party components. MapPoint is independent of Microsoft.
