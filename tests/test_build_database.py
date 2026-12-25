import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

import build_database


class MainTests(unittest.TestCase):

    def test_indexes_discovered_files(self):
        files = ["/tmp/notes.md"]
        report_path = Path("/tmp/simple-rag-index-test.txt")
        output = io.StringIO()

        with mock.patch.object(
            build_database, "discover_files", return_value=files
        ), mock.patch.object(
            build_database, "create_index_report", return_value=report_path
        ), mock.patch.object(build_database, "index_files") as index_files, \
                mock.patch.object(build_database, "remove_index_report") as remove, \
                redirect_stdout(output):
            build_database.main()

        index_files.assert_called_once_with(files)
        remove.assert_called_once_with(report_path)
        self.assertIn(str(report_path), output.getvalue())

    def test_report_lists_files_selected_for_indexing(self):
        files = ["/tmp/notes.md", "/tmp/other.txt"]

        report_path = build_database.create_index_report(files)

        try:
            self.assertEqual(
                report_path.read_text(encoding="utf-8"),
                "Files selected for indexing: 2\n"
                "/tmp/notes.md\n"
                "/tmp/other.txt\n",
            )
        finally:
            report_path.unlink()

    def test_removes_report_when_indexing_fails(self):
        files = ["/tmp/notes.md"]

        with tempfile.TemporaryDirectory() as tmp:
            report_path = Path(tmp) / "index-report.txt"
            report_path.write_text("report", encoding="utf-8")

            with mock.patch.object(
                build_database, "discover_files", return_value=files
            ), mock.patch.object(
                build_database, "create_index_report", return_value=report_path
            ), mock.patch.object(
                build_database, "index_files", side_effect=RuntimeError("failed")
            ), redirect_stdout(io.StringIO()):
                with self.assertRaisesRegex(RuntimeError, "failed"):
                    build_database.main()

            self.assertFalse(report_path.exists())

    def test_skips_indexing_when_no_files(self):
        with mock.patch.object(build_database, "discover_files", return_value=[]), \
                mock.patch.object(build_database, "create_index_report") as create, \
                mock.patch.object(build_database, "index_files") as index_files, \
                redirect_stdout(io.StringIO()):
            build_database.main()

        create.assert_not_called()
        index_files.assert_not_called()


if __name__ == "__main__":
    unittest.main()
