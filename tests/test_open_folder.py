import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import Downlink


class OpenFolderTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name) / 'folder with spaces'

    def test_linux_creates_folder_and_launches_file_manager(self):
        with patch.object(Downlink, 'WINDOWS', False), patch.object(Downlink.sp, 'Popen') as launch:
            Downlink.open_destination_folder(self.path)
            self.assertTrue(self.path.is_dir())
            launch.assert_called_once_with(['xdg-open', str(self.path)])

    def test_windows_creates_folder_and_launches_explorer(self):
        with patch.object(Downlink, 'WINDOWS', True), patch.object(Downlink.os, 'startfile', create=True) as launch:
            Downlink.open_destination_folder(self.path)
            self.assertTrue(self.path.is_dir())
            launch.assert_called_once_with(self.path)

    def test_existing_file_is_reported_without_launching(self):
        self.path.write_text('fixture')
        with patch.object(Downlink, 'WINDOWS', False), patch.object(Downlink.sp, 'Popen') as launch, patch.object(Downlink.messagebox, 'showerror') as error:
            Downlink.open_destination_folder(self.path)
            launch.assert_not_called()
            error.assert_called_once()
            self.assertEqual(self.path.read_text(), 'fixture')

    def test_missing_file_manager_is_reported(self):
        with patch.object(Downlink, 'WINDOWS', False), patch.object(Downlink.sp, 'Popen', side_effect=FileNotFoundError('xdg-open')), patch.object(Downlink.messagebox, 'showerror') as error:
            Downlink.open_destination_folder(self.path)
            error.assert_called_once()


if __name__ == '__main__':
    unittest.main()
