# Third-party notices

This desktop project includes Python adaptations of code from [Vectopix by Juan Gestal](https://github.com/jgestal/Vectopix), including the polygon geometry helpers. The following notice applies to the upstream material.

MIT License

Copyright (c) 2026 Juan Gestal

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

## Windows desktop libraries

MapPoint uses unmodified, dynamically linked Qt 6.12.1 libraries, PySide6 Essentials and Shiboken6 6.12.1 from The Qt Company and contributors under GNU LGPL version 3. CairoSVG 2.9.1 is included under LGPL version 3 or later. MapPoint's own terms do not limit your rights under the licenses of these components. You may replace the libraries with compatible modified versions and reverse engineer the application to debug those modifications.

The Windows package includes [LGPL version 3](LICENSES/LGPL-3.0.txt) and [GPL version 3](LICENSES/GPL-3.0.txt). The accompanying source archive is named `MapPoint-2.5.7-library-sources.zip`. [Source locations and SHA-256 digests](LICENSES/SOURCES.txt) identify the exact upstream archives. PySide and Shiboken share the pyside-setup source tree. Qt Base includes Core, GUI, Widgets and Network. SVG, image formats and translations have separate source archives.

To test a compatible replacement, work on a copy of the extracted folder. Close MapPoint, replace the relevant DLLs or Python modules in `_internal/PySide6`, `_internal/shiboken6` or `_internal/cairosvg`, and restart the program. Keep file names, plug-in paths, x64 architecture and the Python 3.12 ABI compatible. The launcher does not enforce original library signatures.

The portable build includes CPython 3.12.10 (Python Software Foundation, license in `_internal/LICENSE.txt`). NumPy, SciPy, Pillow, cairocffi, cffi, cssselect2, defusedxml, pycparser, tinycss2 and webencodings retain their own licenses in the respective `_internal/*.dist-info` folders. NumPy and SciPy include notices for bundled numerical libraries. Native Cairo is not bundled. See the [Qt source and licensing information](https://doc.qt.io/qtforpython-6/licenses.html) for additional attributions.

**Русский.** Условия MapPoint не ограничивают права на сторонние библиотеки. В папке LICENSES находятся тексты лицензий и адреса исходников. Совместимые библиотеки можно заменить в копии папки _internal.

**Deutsch.** Die Bedingungen von MapPoint schränken die Rechte an den Bibliotheken Dritter nicht ein. Lizenztexte und Quellen stehen im Ordner LICENSES. Kompatible Bibliotheken lassen sich in einer Kopie des Ordners _internal ersetzen.
