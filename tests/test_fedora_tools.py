import unittest

from fedora_tools import select_ffmpeg_asset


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


if __name__ == '__main__':
    unittest.main()
