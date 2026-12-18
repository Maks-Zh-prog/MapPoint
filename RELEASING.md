# Building and releasing MapPoint

## Repository layout

Use the directory containing `main.py`, `README.md` and `.github` as the repository root. Add the extracted files, including hidden files. The full source tree already contains MapPointCore. Do not copy the standalone library archive into the repository.

## Local verification

In a fresh Python 3.12 environment, run the following from the repository root.

```sh
python -m pip install -r requirements.txt pytest
python -m pytest -q
python -m MapPoint --self-test
python -m pip wheel --no-deps --wheel-dir dist .
```

Use the offscreen Qt platform for a machine without a display. For the SVG input test, install the system Cairo library. The timing check depends on CPU load. The font tests use DejaVu, Liberation or corresponding Windows fonts.

## Portable build

Use a separate, clean Python 3.12 x64 environment on the target operating system.

```sh
python -m pip install -r requirements-build.txt
python scripts/build_desktop.py
```

The build script replaces the generated MapPoint folder under dist. It checks the bundled catalogs, documentation and border processing from another working directory. On Windows, keep the full contents of `dist/MapPoint` together. The executable is unsigned. SVG input needs a working native Cairo installation. Check the dependencies and their distribution notices before distributing a binary.

## GitHub Actions

Tests run on Linux with Python 3.12 and 3.13. After tests pass, pushes to main, tags beginning with v and manual runs build the Windows packages. The companion sources job verifies each dependency archive against LICENSES/SOURCES.txt. Pull requests run tests only. These jobs work in private and public repositories. Repository permissions are read-only. No job creates a release or changes visibility.

## Preparing the release

1. Check that the run matches the desired commit. Require both test jobs, both Windows jobs and the source archive job to pass.
2. Extract the **MapPoint-portable** artifact once. Keep the inner ZIP intact. This is the build for users. The separate **MapPoint-Windows-x64** artifact is a PyInstaller comparison build for maintainers.
3. Extract **MapPoint-library-sources** and **MapPointCore-wheel**. Keep the unmodified library source ZIP available alongside the Windows ZIP. The source addresses and SHA-256 values are in LICENSES/SOURCES.txt. To regenerate it, run `python scripts/library_sources.py`.
4. Check the Windows ZIP checksum against the portable job log. Test the unsigned package as a standard Windows user without Python. Try opening the sample map, switching languages, Shift-click, Ctrl+Z, F11, copy, and export. Verify that native Cairo is documented as optional for SVG import.
5. Check prior workflow logs and retained artifacts before changing visibility. Review the license, third-party notices and contact route. Verify that all public examples are safe to share.
6. Only with the owner's approval, create the release for the verified commit using [the prepared notes](RELEASE_NOTES.md). Attach the Windows ZIP, library source ZIP, wheel and checksums. Confirm that the Releases link resolves before announcing it.
