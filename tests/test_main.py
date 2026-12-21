import io
import unittest
from contextlib import redirect_stdout
from unittest import mock

import main


class MainTests(unittest.TestCase):

    def test_indexes_discovered_files(self):
        files = ["/tmp/notes.md"]

        with mock.patch.object(
            main, "discover_files", return_value=files
        ), mock.patch.object(main, "index_files") as index_files, \
                redirect_stdout(io.StringIO()):
            main.main()

        index_files.assert_called_once_with(files)

    def test_skips_indexing_when_no_files(self):
        with mock.patch.object(main, "discover_files", return_value=[]), \
                mock.patch.object(main, "index_files") as index_files, \
                redirect_stdout(io.StringIO()):
            main.main()

        index_files.assert_not_called()


if __name__ == "__main__":
    unittest.main()
