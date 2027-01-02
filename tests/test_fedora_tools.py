import hashlib
import io
import json
import tarfile
import tempfile
import unittest
import subprocess
from pathlib import Path
from unittest.mock import Mock, patch

from fedora_tools import prepare, select_ffmpeg_asset


class FFmpegAssetTests(unittest.TestCase):
    def test_versioned_master_linux_static_gpl(self):
        target = {'name': 'ffmpeg-N-131092-gd54a7f7220-linux64-gpl.tar.xz'}
        assets = [
            {'name': 'ffmpeg-N-131092-gd54a7f7220-linux64-gpl-shared.tar.xz'},
            {'name': 'ffmpeg-N-131092-gd54a7f7220-linux64-lgpl.tar.xz'},
            {'name': 'ffmpeg-n9.1-69-g8cae55430e-linux64-gpl-9.1.tar.xz'},
            {'name': 'ffmpeg-N-131092-gd54a7f7220-linuxarm64-gpl.tar.xz'},
            target,
        ]
        self.assertIs(select_ffmpeg_asset({'assets': assets}), target)

    def test_legacy_master_name(self):
        target = {'name': 'ffmpeg-master-latest-linux64-gpl.tar.xz'}
        self.assertIs(select_ffmpeg_asset({'assets': [target]}), target)

    def test_missing_or_ambiguous_master_is_rejected(self):
        first = {'name': 'ffmpeg-N-131092-gd54a7f7220-linux64-gpl.tar.xz'}
        second = {'name': 'ffmpeg-N-131093-g0123456789-linux64-gpl.tar.xz'}
        for assets in ([], [first, second]):
            with self.subTest(assets=assets):
                with self.assertRaisesRegex(RuntimeError, 'unique Linux'):
                    select_ffmpeg_asset({'assets': assets})


class SystemFFmpegTests(unittest.TestCase):
    codecs = (
        'libx264', 'libmp3lame', 'libvpx-vp9', 'libtheora', 'libopus',
        'libvorbis', 'wmav2', 'wmv2', 'mpeg4', 'aac',
    )

    def encoder_listing(self, replacement=None):
        names = [replacement if name == 'libx264' and replacement else name
                 for name in self.codecs]
        return '\n'.join(f' V..... {name} encoder description' for name in names)

    @patch('fedora_tools.Path.is_file', return_value=True)
    @patch('fedora_tools.shutil.which', return_value='/fixture/bin/ffmpeg')
    @patch('fedora_tools.platform.machine', return_value='x86_64')
    @patch('fedora_tools.os.access', return_value=True)
    @patch('fedora_tools.subprocess.check_output', side_effect=OSError('probe unavailable'))
    def test_broken_probe_can_reuse_existing_private_build(self, probe, access, machine, which, is_file):
        home = Path('fixture-data')
        self.assertEqual(prepare(Mock(), home), home / 'media')

    @patch('fedora_tools.shutil.which', return_value='/fixture/bin/ffmpeg')
    @patch('fedora_tools.platform.machine', return_value='aarch64')
    @patch('fedora_tools.subprocess.check_output')
    def test_exact_system_encoders(self, probe, machine, which):
        probe.return_value = self.encoder_listing()
        self.assertIsNone(prepare(Mock(), None))

    @patch('fedora_tools.shutil.which', return_value='/fixture/bin/ffmpeg')
    @patch('fedora_tools.platform.machine', return_value='aarch64')
    @patch('fedora_tools.subprocess.check_output')
    def test_similar_encoder_name_is_not_accepted(self, probe, machine, which):
        probe.return_value = self.encoder_listing('libx264rgb')
        with self.assertRaisesRegex(RuntimeError, 'full codec support'):
            prepare(Mock(), None)

    @patch('fedora_tools.shutil.which', return_value='/fixture/bin/ffmpeg')
    @patch('fedora_tools.platform.machine', return_value='aarch64')
    @patch('fedora_tools.subprocess.check_output')
    def test_broken_system_ffmpeg_gets_useful_error(self, probe, machine, which):
        probe.side_effect = subprocess.CalledProcessError(1, ['ffmpeg'])
        with self.assertRaisesRegex(RuntimeError, 'full codec support'):
            prepare(Mock(), None)


class PrivateFFmpegTests(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.home = Path(root.name)
        self.media = self.home / 'media'
        self.media.mkdir()
        for target, value in (('fedora_tools.shutil.which', None),
                              ('fedora_tools.platform.machine', 'x86_64')):
            mock = patch(target, return_value=value)
            mock.start()
            self.addCleanup(mock.stop)
        self.job = Mock()

    def mock_archive(self, members):
        buffer = io.BytesIO()
        with tarfile.open(fileobj=buffer, mode='w:xz') as archive:
            for name, data in members:
                entry = tarfile.TarInfo(name)
                entry.size = len(data)
                archive.addfile(entry, io.BytesIO(data))
        package = buffer.getvalue()
        release = {'assets': [{'name': 'ffmpeg-master-latest-linux64-gpl.tar.xz',
                              'browser_download_url': 'https://example.invalid/tools.tar.xz',
                              'size': len(package),
                              'digest': 'sha256:' + hashlib.sha256(package).hexdigest()}]}
        return patch('fedora_tools.urllib.request.urlopen',
                     side_effect=[io.BytesIO(json.dumps(release).encode()), io.BytesIO(package)])

    def test_missing_binary_preserves_existing_cache(self):
        cached = self.media / 'ffmpeg'
        cached.write_bytes(b'previous')
        with self.mock_archive([('build/bin/ffmpeg', b'new')]):
            with self.assertRaisesRegex(RuntimeError, 'incomplete FFmpeg'):
                prepare(self.job, self.home)
        self.assertEqual(cached.read_bytes(), b'previous')
        self.assertFalse((self.media / 'ffprobe').exists())

    def test_duplicate_binary_is_rejected(self):
        with self.mock_archive([('one/bin/ffmpeg', b'one'), ('two/bin/ffmpeg', b'two'),
                                ('build/bin/ffprobe', b'probe')]):
            with self.assertRaisesRegex(RuntimeError, 'duplicate FFmpeg'):
                prepare(self.job, self.home)
        self.assertFalse((self.media / 'ffmpeg').exists())
        self.assertFalse((self.media / 'ffprobe').exists())

    def test_valid_pair_is_installed_after_verification(self):
        with self.mock_archive([('build/bin/ffmpeg', b'encoder'),
                                ('build/bin/ffprobe', b'probe')]):
            self.assertEqual(prepare(self.job, self.home), self.media)
        self.assertEqual((self.media / 'ffmpeg').read_bytes(), b'encoder')
        self.assertEqual((self.media / 'ffprobe').read_bytes(), b'probe')

    def test_cancel_before_publishing_preserves_cache(self):
        cached = self.media / 'ffmpeg'
        cached.write_bytes(b'previous')
        self.job.check.side_effect = [None, None, None, RuntimeError('cancelled')]
        with self.mock_archive([('build/bin/ffmpeg', b'encoder'),
                                ('build/bin/ffprobe', b'probe')]):
            with self.assertRaisesRegex(RuntimeError, 'cancelled'):
                prepare(self.job, self.home)
        self.assertEqual(cached.read_bytes(), b'previous')
        self.assertFalse((self.media / 'ffprobe').exists())

    def test_directories_are_not_valid_cached_executables(self):
        for name in ('ffmpeg', 'ffprobe'):
            (self.media / name).mkdir()
        with patch('fedora_tools.os.access', return_value=True):
            with patch('fedora_tools.urllib.request.urlopen') as fetch:
                with self.assertRaisesRegex(RuntimeError, 'non-file entry'):
                    prepare(self.job, self.home)
                fetch.assert_not_called()


if __name__ == '__main__':
    unittest.main()
