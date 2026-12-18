# MapPoint 2.5.7 · Windows x64 · portable edition

Extract the complete folder into a writable directory. Keep MapPoint.exe and _internal together. Double-click MapPoint.exe. Python is bundled. No installation or network connection is required for PNG or JPEG maps. SVG input needs native Cairo. SVG export is independent of Cairo. This build is unsigned.

Test the map in _internal/MapPointDocs/sample.png. Prepare regions, select a region and Shift-click its neighbour. Check Ctrl+Z and export to a folder of your choice. English, Russian and German help files are in _internal/MapPointDocs.

## Проверка на Windows x64

Распакуйте архив целиком. Оставьте папку _internal рядом с MapPoint.exe и запустите его двойным щелчком. Python уже внутри. Для импорта SVG требуется системная библиотека Cairo. Для экспорта SVG она не нужна. Сборка без цифровой подписи.

Откройте _internal/MapPointDocs/sample.png, подготовьте области и выберите одну из них. Удерживая Shift, щёлкните по соседней. Проверьте отмену через Ctrl+Z и экспорт в свою папку. Подсказки открываются по F1. Если что-то не работает, сохраните текст ошибки.

## Selbsttest / Self-test / Самопроверка

In PowerShell, from the extracted folder, the following command prints the process exit code. Zero means the offline test succeeded.

```powershell
(Start-Process -FilePath '.\MapPoint.exe' -ArgumentList '--self-test' -Wait -PassThru).ExitCode
```

Project license and Vectopix attribution are in the top-level folder. Component licenses and metadata are in _internal, including LICENSE.txt for CPython and the *.dist-info directories. See LICENSES for LGPL and GPL texts. Library sources are in the separate MapPoint-2.5.7-library-sources.zip package.
