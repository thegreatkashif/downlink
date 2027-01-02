"""Use a complete system FFmpeg or install a private build for Fedora x86_64."""
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
import urllib.request


_MASTER_ASSET = re.compile(r'ffmpeg-(?:master-latest|N-[0-9]+-g[0-9a-f]+)-linux64-gpl\.tar\.xz\Z')


def select_ffmpeg_asset(release):
    """Select exactly one Linux x86_64 static GPL master build."""
    matches = [asset for asset in release['assets'] if _MASTER_ASSET.fullmatch(asset['name'])]
    if len(matches) != 1:
        raise RuntimeError('Could not identify a unique Linux x86_64 static FFmpeg build.')
    return matches[0]


def prepare(job, home):
    if shutil.which('ffmpeg') and shutil.which('ffprobe'):
        try:
            listing = subprocess.check_output(['ffmpeg', '-hide_banner', '-encoders'], text=True)
        except (OSError, subprocess.CalledProcessError):
            listing = ''
        # Match encoder names, not description text or similarly named codecs.
        encoders = set(re.findall(r'^\s*[VAS][A-Z.]{5}\s+(\S+)', listing, re.MULTILINE))
        if all(codec in encoders for codec in ('libx264', 'libmp3lame', 'libvpx-vp9', 'libtheora', 'libopus', 'libvorbis', 'wmav2', 'wmv2', 'mpeg4', 'aac')):
            return None
    if platform.machine() != 'x86_64':
        raise RuntimeError('Install FFmpeg and ffprobe with full codec support.')
    folder = home / 'media'
    files = ('ffmpeg', 'ffprobe')
    if all((folder / name).is_file() and os.access(folder / name, os.X_OK) for name in files):
        return folder
    if any((folder / name).exists() and not (folder / name).is_file() for name in files):
        raise RuntimeError('Private FFmpeg cache contains a non-file entry. Check the media folder.')
    folder.mkdir(parents=True, exist_ok=True)
    job.report('Finding FFmpeg for Linux…', None)
    endpoint = 'https://api.github.com/repos/FFmpeg-Builds/FFmpeg-Builds/releases/latest'
    with urllib.request.urlopen(endpoint, timeout=45) as response:
        release = json.load(response)
    asset = select_ffmpeg_asset(release)
    with tempfile.TemporaryDirectory(dir=folder) as tmp:
        package = Path(tmp) / 'tools.tar.xz'
        digest = hashlib.sha256()
        with urllib.request.urlopen(asset['browser_download_url'], timeout=60) as response, package.open('wb') as out:
            while block := response.read(512 * 1024):
                job.check()
                digest.update(block)
                out.write(block)
                job.report('Downloading FFmpeg', out.tell() * 100 / asset['size'])
        if 'sha256:' + digest.hexdigest() != asset.get('digest'):
            raise RuntimeError('FFmpeg checksum mismatch. Retry the download.')
        job.report('Installing FFmpeg…', None)
        found = set()
        with tarfile.open(package, 'r|xz') as archive:
            for member in archive:
                job.check()
                name = Path(member.name).name
                if member.isfile() and name in files and member.name.endswith('/bin/' + name):
                    if name in found:
                        raise RuntimeError('Archive contains a duplicate FFmpeg executable.')
                    found.add(name)
                    staged = Path(tmp) / name
                    with archive.extractfile(member) as src, staged.open('wb') as dst:
                        shutil.copyfileobj(src, dst)
                    staged.chmod(0o755)
        if found != set(files):
            raise RuntimeError('Archive contains an incomplete FFmpeg executable pair.')
        job.check()
        for name in files:
            (Path(tmp) / name).replace(folder / name)
    return folder
