"""Reproduce the companion archive from checksummed upstream source distributions."""
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dist' / 'MapPoint-2.5.7-library-sources.zip'


def assemble(cache, download=False):
    OUT.parent.mkdir(exist_ok=True)
    records = (ROOT / 'LICENSES/SOURCES.txt').read_text(encoding='utf-8').splitlines()
    archives = []
    for line in records:
        digest, url = line.split()
        path = cache / url.rsplit('/',1)[1]
        if download:
            subprocess.run(['curl','-fsSL','--retry','2','--max-time','180',url,'-o',str(path)],check=True)
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f'Source hash mismatch for {path.name}')
        archives.append(path)
    with ZipFile(OUT, 'w') as z:
        for path in archives:
            z.write(path, path.name)
        for path in sorted((ROOT/'LICENSES').glob('*.txt')):
            z.write(path,'LICENSES/'+path.name)
        z.write(ROOT/'THIRD_PARTY_NOTICES.md','THIRD_PARTY_NOTICES.md')
    with ZipFile(OUT) as z:
        if z.testzip() is not None:
            raise ValueError('Companion ZIP failed integrity check')
    print(OUT.name,hashlib.sha256(OUT.read_bytes()).hexdigest())


if __name__ == '__main__':
    if len(sys.argv) == 2:
        assemble(Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory() as work:
            assemble(Path(work), download=True)
