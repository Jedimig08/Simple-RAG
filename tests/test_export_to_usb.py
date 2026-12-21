import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import export_to_usb


class MountDetectionTests(unittest.TestCase):

    def test_collects_mount_on_usb_child_partition(self):
        devices = [{
            "name": "sdb",
            "tran": "usb",
            "children": [
                {"name": "sdb1", "mountpoint": "/run/media/mnadais/USB"}
            ],
        }]

        self.assertEqual(
            export_to_usb.collect_usb_mounts(devices),
            [Path("/run/media/mnadais/USB")],
        )

    def test_falls_back_to_removable_media_roots(self):
        with mock.patch.object(
            export_to_usb.subprocess, "run", side_effect=OSError
        ), mock.patch.object(
            export_to_usb,
            "REMOVABLE_ROOTS",
            (Path("/media/mnadais"),)
        ), mock.patch.object(
            Path, "is_dir", return_value=True
        ), mock.patch.object(
            Path, "iterdir", return_value=[Path("/media/mnadais/STICK")]
        ), mock.patch.object(
            Path, "is_mount", return_value=True
        ):
            mounts = export_to_usb.find_usb_mountpoints()

        self.assertEqual(mounts, [Path("/media/mnadais/STICK")])

    def test_single_detected_drive_is_selected(self):
        with mock.patch.object(
            export_to_usb,
            "find_usb_mountpoints",
            return_value=[Path("/tmp/usb")]
        ), mock.patch.object(
            Path, "is_dir", return_value=True
        ), mock.patch.object(
            export_to_usb.os, "access", return_value=True
        ):
            mount = export_to_usb.select_usb_mount()

        self.assertEqual(mount, Path("/tmp/usb"))

    def test_multiple_drives_require_explicit_choice(self):
        with mock.patch.object(
            export_to_usb,
            "find_usb_mountpoints",
            return_value=[Path("/tmp/a"), Path("/tmp/b")]
        ), mock.patch.object(
            Path, "is_dir", return_value=True
        ), mock.patch.object(
            export_to_usb.os, "access", return_value=True
        ), self.assertRaises(RuntimeError):
            export_to_usb.select_usb_mount()

    def test_explicit_usb_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(
                export_to_usb.select_usb_mount(tmp),
                Path(tmp).resolve(),
            )

    def test_mount_inside_scanned_directory_is_rejected(self):
        with mock.patch.object(Path, "is_dir", return_value=True), \
                self.assertRaises(RuntimeError):
            export_to_usb.select_usb_mount("/home/mnadais/USB")


class CopyTests(unittest.TestCase):

    def test_relative_destination_keeps_home_structure(self):
        result = export_to_usb.relative_destination(
            Path.home() / "Documents" / "notes.md"
        )

        self.assertEqual(result, Path("Documents/notes.md"))

    def test_copy_and_skip_identical_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source" / "Documents" / "notes.md"
            source.parent.mkdir(parents=True)
            source.write_text("hello\n" * 100, encoding="utf-8")
            destination = root / "usb" / export_to_usb.USB_FOLDER_NAME

            with mock.patch.object(
                Path, "home", return_value=root / "source"
            ), redirect_stdout(io.StringIO()):
                copied, unchanged, failed, size = (
                    export_to_usb.copy_files([str(source)], destination)
                )
                copied_again, unchanged_again, failed_again, _ = (
                    export_to_usb.copy_files([str(source)], destination)
                )

            self.assertEqual((copied, unchanged, failed), (1, 0, 0))
            self.assertEqual(
                (copied_again, unchanged_again, failed_again),
                (0, 1, 0),
            )
            self.assertEqual(size, source.stat().st_size)
            self.assertEqual(
                (destination / "Documents" / "notes.md").read_text(
                    encoding="utf-8"
                ),
                source.read_text(encoding="utf-8"),
            )

    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "notes.md"
            source.write_text("hello\n" * 100, encoding="utf-8")
            destination = root / "usb" / export_to_usb.USB_FOLDER_NAME

            with mock.patch.object(
                Path, "home", return_value=root
            ), redirect_stdout(io.StringIO()):
                copied, unchanged, failed, _ = export_to_usb.copy_files(
                    [str(source)], destination, dry_run=True
                )

            self.assertEqual((copied, unchanged, failed), (1, 0, 0))
            self.assertFalse(destination.exists())


if __name__ == "__main__":
    unittest.main()
