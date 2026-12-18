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

The workflow runs the test suite on Linux with Python 3.12 and 3.13 and builds the library wheel. To request a Windows x64 artifact, use a private repository and select **Actions → Test and build MapPoint → Run workflow**, or push to its main branch. Both Windows jobs are restricted to private repositories. The additional portable job builds the launcher with MinGW-w64 and verifies the extracted archive on Windows. The workflow never publishes a release. The Windows build runs after the tests pass. Download `MapPoint-Windows-x64` and `MapPointCore-wheel` from the workflow run. The workflow has read-only repository permissions and creates no public release.

## Release checklist

- Check versions in both packages, pyproject.toml, the launch script, guides and changelog.
- Review the author profile, permission request channel and third-party notices. The canonical Russian agreement is in LICENSE. The two other translations are in MapPointDocs.
- Test the Windows folder on a clean computer. Open the bundled sample map, then verify all three languages, selection, editing and export. Check the black exclusion switch in both states.
- When ready to publish, attach the tested Windows folder as a ZIP and the standalone wheel to the matching GitHub release. Keep private maps and local configuration out of the repository.
