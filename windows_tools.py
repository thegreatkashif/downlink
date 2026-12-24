"""Install pinned Windows x64 tools in the current user's local app data."""
import hashlib
import os
from pathlib import Path
import shutil
import tempfile
import urllib.request
import zipfile

PACKAGES = [
    ('yt-dlp', 'https://github.com/yt-dlp/yt-dlp/releases/download/2026.12.12/yt-dlp.exe',
     '4ecf269cf8d492df9a1e5c8b52658a2b531bb18cb7739045229707fa3d8c76b6', ['yt-dlp.exe']),
    ('Node.js', 'https://nodejs.org/dist/v24.24.0/node-v24.24.0-win-x64.zip',
     '97cde0e6f2bfc44422cdb37ea507ca06f257b8bd70852ee532d44684e46561fc', ['node.exe']),
    ('FFmpeg', 'https://github.com/GyanD/codexffmpeg/releases/download/9.1/ffmpeg-9.1-essentials_build.zip',
     'b9bbbb3acece000cbeec994f856649354e52c773807841e78908374b24d658fd', ['ffmpeg.exe','ffprobe.exe']),
]


def install(job):
    folder = Path(os.environ['LOCALAPPDATA']) / 'Downlink' / 'tools-v1'
    folder.mkdir(parents=True, exist_ok=True)
    for name, url, checksum, files in PACKAGES:
        if all((folder / file).is_file() for file in files):
            continue
        job.report('Downloading ' + name + '…', None)
        with tempfile.TemporaryDirectory(dir=folder) as tmp:
            package = Path(tmp) / 'package'
            digest = hashlib.sha256()
            with urllib.request.urlopen(url, timeout=45) as response, package.open('wb') as out:
                size = int(response.headers.get('Content-Length', 0))
                while block := response.read(512 * 1024):
                    job.check()
                    out.write(block)
                    digest.update(block)
                    if size:
                        job.report('Downloading ' + name, out.tell() * 100 / size)
            if digest.hexdigest() != checksum:
                raise RuntimeError(name + ' checksum mismatch. Installation stopped.')
            job.report('Installing ' + name + '…', None)
            if url.endswith('.zip'):
                with zipfile.ZipFile(package) as archive:
                    for file in files:
                        job.check()
                        member, = [p for p in archive.namelist() if p.endswith('/' + file)]
                        with archive.open(member) as src, (Path(tmp) / file).open('wb') as dst:
                            shutil.copyfileobj(src, dst)
                        (Path(tmp) / file).replace(folder / file)
            else:
                package.replace(folder / files[0])
    return folder
