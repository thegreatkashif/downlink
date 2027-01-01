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

    @patch('fedora_tools.shutil.which', return_value='/fixture/bin/ffmpeg')
    @patch('fedora_tools.platform.machine', return_value='x86_64')
    @patch('fedora_tools.os.access', return_value=True)
    @patch('fedora_tools.subprocess.check_output', side_effect=OSError('probe unavailable'))
    def test_broken_probe_can_reuse_existing_private_build(self, probe, access, machine, which):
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


if __name__ == '__main__':
    unittest.main()
