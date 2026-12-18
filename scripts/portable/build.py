"""Create a Windows x64 portable build with MinGW-w64 and Python 3.12."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT/'dist'
OUT.mkdir(exist_ok=True)
URL = 'https://www.python.org/ftp/python/3.12.10/python-3.12.10-embed-amd64.zip'
SHA = '4acbed6dd1c744b0376e3b1cf57ce906f9dc9e95e68824584c8099a63025a3c3'


def include(name):
    parts = name.split('/')
    if 'tests' in parts or '__pycache__' in parts or name.endswith(('.pyc','.pyo')):
        return False
    if not name.startswith('PySide6/'):
        return True
    file = parts[-1]
    if len(parts) == 2:
        if file.startswith('Qt'):
            return file in {f'Qt{n}{m}.{ext}' for n,ext in [('6','dll'),('','pyd')]
                for m in ['Core','Gui','Widgets','Svg','Network']}
        return file.endswith(('.py','.dll')) and not file.startswith('pyside6qml')
    if parts[1] == 'plugins':
        if file == 'qpdf.dll':
            return False
        return parts[2] in ('styles','imageformats','iconengines') or file in ('qwindows.dll','qoffscreen.dll')
    return file in ('qtbase_de.qm','qtbase_ru.qm','qtbase_en.qm')


def build():
    with TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        local = len(sys.argv) == 3
        archive = Path(sys.argv[1]) if local else tmp/'runtime.zip'
        wheels = Path(sys.argv[2]) if local else tmp/'wheels'
        if not local:
            subprocess.run(['curl','-fsSL',URL,'-o',str(archive)],check=True)
            subprocess.run([sys.executable,'-m','pip','download','--dest',str(wheels),
                '--only-binary=:all:','--no-deps','--platform','win_amd64','--python-version','312',
                '--require-hashes','-r',str(HERE/'windows.lock')],check=True)
        if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA:
            raise ValueError('Embedded Python checksum mismatch')
        folder = tmp/'MapPoint'
        files = folder/'_internal'
        files.mkdir(parents=True)
        compiler = shutil.which('x86_64-w64-mingw32-gcc-posix') or shutil.which('x86_64-w64-mingw32-gcc')
        if not compiler and sys.platform == 'win32':
            compiler = shutil.which('gcc')
        if not compiler:
            raise RuntimeError('MinGW-w64 compiler required')
        windres = shutil.which("x86_64-w64-mingw32-windres") or shutil.which("windres")
        if not windres:
            raise RuntimeError("MinGW-w64 windres required")
        resource = tmp/'launcher.o'
        subprocess.run([windres,'-i',str(HERE/'launcher.rc'),'-O','coff','-o',str(resource),
                        '--preprocessor='+compiler,'--preprocessor-arg=-E','--preprocessor-arg=-xc',
                        '--preprocessor-arg=-DRC_INVOKED'],check=True,cwd=ROOT)
        subprocess.run([compiler,'-Wall','-O2','-s','-mwindows','-municode','-Wl,--no-insert-timestamp',
                        '-o',str(folder/'MapPoint.exe'),str(HERE/'launcher.c'),str(resource)],check=True)
        with ZipFile(archive) as z:
            z.extractall(files)
        (files/'python312._pth').write_text('python312.zip\n.\nimport site\n',encoding='ascii')
        for record in (HERE/'windows.lock').read_text().splitlines():
            package, sha = record.split(' --hash=sha256:')
            wheel, = wheels.glob(package.replace('==','-')+'-*.whl')
            if hashlib.sha256(wheel.read_bytes()).hexdigest() != sha:
                raise ValueError(wheel.name)
            with ZipFile(wheel) as z:
                for n in z.namelist():
                    if include(n):
                        z.extract(n,files)
        for f in ('MapPoint','MapPointCore','MapPointDocs'):
            shutil.copytree(ROOT/f,files/f,ignore=shutil.ignore_patterns('__pycache__','*.pyc','.DS_Store'))
        for f in ('THIRD_PARTY_NOTICES.md','LICENSE'):
            shutil.copyfile(ROOT/f,files/f)
            shutil.copyfile(ROOT/f,folder/f)
        for dest in (folder,files):
            shutil.copytree(ROOT/'LICENSES',dest/'LICENSES')
        shutil.copyfile(HERE/'start.py',files/'start.py')
        shutil.copyfile(HERE/'TESTING.md',folder/'START-HERE.md')
        out = OUT/'MapPoint-2.5.7-Windows-x64.zip'
        with ZipFile(out,'w',ZIP_DEFLATED,compresslevel=5) as z:
            for f in sorted(folder.rglob('*')):
                if f.is_file():
                    z.write(f,f.relative_to(tmp).as_posix())
        with ZipFile(out) as z:
            assert z.testzip() is None
        print(out.name,out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest())


if __name__=='__main__':
    build()
